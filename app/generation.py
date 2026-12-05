import re

from app.db import get_connection, serialize_orientation
from app.retrieval import normalizar_texto, recuperar_contexto
from app.vocabulario import documento_por_chave, fato_por_chave


def _source(kind, identifier, title=None):
    if kind == "caso":
        label = f"Caso {identifier}"
    else:
        label = f"Orientação {identifier}" + (f" — {title}" if title else "")
    return {"tipo": kind, "id": identifier, "rotulo": label}


def _orientation_rows(contexto):
    orientations = contexto.get("orientacoes", [])
    required_fields = {
        "documentos_exigidos", "informacoes_confirmar", "proximos_passos",
        "checklist_peticao",
    }
    if all(required_fields.issubset(item) for item in orientations):
        return sorted(orientations, key=lambda item: item["id"])
    ids = [item["id"] for item in orientations]
    if not ids:
        return []
    conn = get_connection()
    try:
        placeholders = ",".join("?" for _ in ids)
        rows = conn.execute(
            f"SELECT * FROM orientacoes WHERE id IN ({placeholders}) ORDER BY id",
            ids,
        ).fetchall()
        return [serialize_orientation(row) for row in rows]
    finally:
        conn.close()


def _geral_source(orientations):
    row = next((item for item in orientations if item["id"] == "ORI-SINT-GER-01"), None)
    if row:
        return _source("orientacao", row["id"], row["titulo"])
    return _source("orientacao", "ORI-SINT-GER-01", "Documentação e revisão geral")


def _case_sources_by_fact(context_cases):
    ids = [item["caso"]["id"] for item in context_cases]
    if not ids:
        return {}
    conn = get_connection()
    try:
        placeholders = ",".join("?" for _ in ids)
        rows = conn.execute(
            f"""SELECT f.chave,f.descricao,c.id,c.area
                FROM fatos f JOIN casos c ON c.id=f.caso_id
                WHERE c.id IN ({placeholders}) ORDER BY c.data_registro DESC""",
            ids,
        ).fetchall()
        result = {}
        for row in rows:
            result.setdefault(row["chave"], {"descricao": row["descricao"], "casos": []})
            result[row["chave"]]["casos"].append(row["id"])
        return result
    finally:
        conn.close()


def _case_documents(case_id):
    conn = get_connection()
    try:
        return [dict(row) for row in conn.execute(
            "SELECT chave,nome,status FROM documentos WHERE caso_id=?", (case_id,)
        ).fetchall()]
    finally:
        conn.close()


def _dedupe(items):
    seen = set()
    result = []
    for item in items:
        if item["texto"] not in seen and item.get("fontes"):
            seen.add(item["texto"])
            result.append(item)
    return result


def gerar_orientacao(demanda, contexto):
    orientations = _orientation_rows(contexto)
    cases = contexto.get("casos_semelhantes", [])
    presented = set(demanda.get("documentos_apresentados") or [])
    pending = set(demanda.get("documentos_pendentes") or [])
    query_facts = set(demanda.get("fatos") or [])
    documents = []
    confirmations = []
    next_steps = []
    observations = []

    for orientation in orientations:
        source = _source("orientacao", orientation["id"], orientation["titulo"])
        for key in orientation["documentos_exigidos"]:
            if key in presented:
                continue
            entry = documento_por_chave(key, demanda.get("area"))
            name = entry["nome"] if entry else key.replace("_", " ")
            text = f"Solicitar: {name}"
            if key in pending:
                text += " — já registrado como pendente"
            documents.append({"texto": text, "fontes": [source], "confianca": "sustentado"})
        for text in orientation["informacoes_confirmar"]:
            confirmations.append({"texto": text, "fontes": [source], "confianca": "sustentado"})
        for text in orientation["proximos_passos"]:
            next_steps.append({"texto": text, "fontes": [source], "confianca": "sustentado"})

    for case_entry in cases:
        case = case_entry["caso"]
        if case_entry["grupo"] != "concluido" or case.get("resultado") != "Desfavorável":
            continue
        for document in _case_documents(case["id"]):
            key = document["chave"]
            if document["status"] != "pendente" or key in presented:
                continue
            entry = documento_por_chave(key, demanda.get("area"))
            name = entry["nome"] if entry else document["nome"]
            text = (
                f"Verificar a possibilidade de obter {name}: constava como pendente no caso "
                f"{case['id']} (concluído, desfavorável). Isso não indica causa do resultado."
            )
            documents.append({
                "texto": text, "fontes": [_source("caso", case["id"])], "confianca": "parcial",
            })

    fact_cases = _case_sources_by_fact(cases)
    for key, info in fact_cases.items():
        sources = list(dict.fromkeys(info["casos"]))
        if key in query_facts or len(sources) < 2:
            continue
        entry = fato_por_chave(key, demanda.get("area"))
        description = entry["descricao"] if entry else info["descricao"]
        case_ids = ", ".join(sources)
        confirmations.append({
            "texto": f"Confirmar se ocorreu: {description} (registrado nos casos {case_ids})",
            "fontes": [_source("caso", case_id) for case_id in sources],
            "confianca": "parcial",
        })

    completed = [item for item in cases if item["grupo"] == "concluido"]
    for item in completed[:2]:
        case = item["caso"]
        if case.get("encaminhamento"):
            next_steps.append({
                "texto": f"Referência: no caso {case['id']} ({case.get('resultado') or 'sem resultado'}) o encaminhamento registrado foi: {case['encaminhamento']}",
                "fontes": [_source("caso", case["id"])], "confianca": "parcial",
            })

    general_source = _geral_source(orientations)
    for alert in contexto.get("alertas", []):
        sources = [_source("caso", case_id) for case_id in alert.get("casos", [])]
        observations.append({
            "texto": alert["mensagem"],
            "fontes": sources or [general_source],
            "confianca": "parcial",
        })

    return {
        "informacoes_a_confirmar": _dedupe(confirmations),
        "documentos_a_solicitar": _dedupe(documents),
        "proximos_passos": _dedupe(next_steps),
        "observacoes": _dedupe(observations),
    }


def _contains_keyword(text, keywords):
    normalized = normalizar_texto(text)
    return any(normalizar_texto(keyword) in normalized for keyword in keywords)


def _sentence_containing(text, keywords):
    for match in re.finditer(r"[^.!?\n]*", text):
        sentence = match.group(0).strip()
        if sentence and any(normalizar_texto(word) in normalizar_texto(sentence) for word in keywords):
            return sentence
    return None


def _amounts(text):
    values = {}
    for match in re.finditer(r"R\$\s*([\d.]+,\d{2})", text or "", flags=re.IGNORECASE):
        raw = match.group(1)
        cents = int(raw.replace(".", "").replace(",", ""))
        values[cents] = match.group(0)
    return values


def _ger_checklist_source(orientations, checklist_key):
    general = next((item for item in orientations if item["id"] == "ORI-SINT-GER-01"), None)
    if not general:
        return _geral_source(orientations)
    checklist = next((item for item in general["checklist_peticao"] if item["chave"] == checklist_key), None)
    return _source("orientacao", general["id"], general["titulo"] + (f" — {checklist['item']}" if checklist else ""))


def revisar_minuta(demanda, minuta, contexto):
    orientations = _orientation_rows(contexto)
    cases = contexto.get("casos_semelhantes", [])
    observations = []
    for orientation in orientations:
        source = _source("orientacao", orientation["id"], orientation["titulo"])
        for item in orientation["checklist_peticao"]:
            if not _contains_keyword(minuta, item["palavras_chave"]):
                observations.append({
                    "categoria": "lacuna",
                    "texto": f"Não localizado na minuta: {item['item']}",
                    "trecho": None, "fontes": [source],
                })

    general = _ger_checklist_source(orientations, "provas")
    for key in demanda.get("documentos_pendentes") or []:
        entry = documento_por_chave(key, demanda.get("area"))
        if not entry or not _contains_keyword(minuta, entry["palavras_chave"]):
            continue
        trecho = _sentence_containing(minuta, entry["palavras_chave"])
        observations.append({
            "categoria": "inconsistencia",
            "texto": f"A minuta menciona {entry['nome']}, mas o documento está registrado como pendente na triagem",
            "trecho": trecho, "fontes": [general],
        })

    demand_amounts = _amounts(demanda.get("resumo_fatos") or "")
    minute_amounts = _amounts(minuta or "")
    if demand_amounts.keys() != minute_amounts.keys() and (demand_amounts or minute_amounts):
        left = ", ".join(demand_amounts[key] for key in sorted(demand_amounts)) or "nenhum valor em reais"
        right = ", ".join(minute_amounts[key] for key in sorted(minute_amounts)) or "nenhum valor em reais"
        observations.append({
            "categoria": "inconsistencia",
            "texto": f"Os valores em reais divergem entre a triagem ({left}) e a minuta ({right}); conferir com os documentos.",
            "trecho": None, "fontes": [_ger_checklist_source(orientations, "valores")],
        })

    for key in demanda.get("fatos") or []:
        entry = fato_por_chave(key, demanda.get("area"))
        if entry and not _contains_keyword(minuta, entry["palavras_chave"]):
            observations.append({
                "categoria": "conferir",
                "texto": f"Fato registrado na triagem não aparece na minuta: {entry['descricao']}",
                "trecho": None,
                "fontes": [_ger_checklist_source(orientations, "fatos")],
            })

    for item in cases:
        case = item["caso"]
        if item["grupo"] == "concluido" and case.get("resultado") == "Desfavorável":
            observations.append({
                "categoria": "conferir",
                "texto": f"Comparar a narrativa com o caso {case['id']} (desfavorável) para conferência pela equipe",
                "trecho": None, "fontes": [_source("caso", case["id"])],
            })

    seen = set()
    result = []
    for item in observations:
        if item["texto"] not in seen and item["fontes"]:
            seen.add(item["texto"])
            result.append(item)
    return result
