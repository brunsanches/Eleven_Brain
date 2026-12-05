import re
import unicodedata

from app.db import case_responsaveis, get_connection, serialize_orientation
from app.vocabulario import documento_por_chave, fato_por_chave


STOPWORDS = {
    "para", "como", "mais", "menos", "muito", "muita", "muitos", "muitas", "esse",
    "essa", "isso", "aquele", "aquela", "quando", "onde", "sobre", "entre", "depois",
    "antes", "porque", "pois", "pela", "pelas", "pelo", "pelos", "com", "sem", "uma",
    "umas", "uns", "dos", "das", "que", "quem", "qual", "quais", "nas", "nos",
    "está", "estao", "foram", "seria", "sido", "tem", "têm", "houve", "havia",
    "assistida", "ficticia", "ficticio",
}


def normalizar_texto(value):
    text = unicodedata.normalize("NFD", (value or "").lower())
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")
    return text


def tokens(value):
    return {
        token for token in re.findall(r"[a-z0-9]+", normalizar_texto(value))
        if len(token) > 3 and token not in STOPWORDS
    }


def _loads(rows, key):
    return [dict(row) for row in rows]


def _case_data(conn, case):
    facts = conn.execute("SELECT id,chave,descricao FROM fatos WHERE caso_id=? ORDER BY id", (case["id"],)).fetchall()
    docs = conn.execute("SELECT id,chave,nome,status FROM documentos WHERE caso_id=? ORDER BY id", (case["id"],)).fetchall()
    summary = {key: case[key] for key in (
        "id", "area", "tipo_demanda", "resumo_fatos", "situacao", "resultado",
        "encaminhamento", "data_registro", "fonte",
    )}
    summary["responsaveis"] = case_responsaveis(conn, case["id"])
    return summary, facts, docs


def _inconsistencias(case, docs):
    issues = []
    concluded = case["situacao"] in ("Concluído", "Arquivado")
    if concluded and case["resultado"] is None:
        issues.append("Situação concluída sem resultado registrado")
    if not concluded and case["resultado"] is not None:
        issues.append(f"Situação '{case['situacao']}' mas resultado '{case['resultado']}' registrado")
    statuses = {}
    for doc in docs:
        statuses.setdefault(doc["chave"], set()).add(doc["status"])
    for chave, values in statuses.items():
        if values == {"apresentado", "pendente"}:
            entry = documento_por_chave(chave, case["area"])
            name = entry["nome"] if entry else chave.replace("_", " ")
            issues.append(f"Documento '{name}' registrado como apresentado e pendente")
    return issues


def _alert(tipo, mensagem, casos=None):
    return {"tipo": tipo, "mensagem": mensagem, "casos": casos or []}


def recuperar_contexto(demanda, excluir_caso_id=None):
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM casos WHERE area=? ORDER BY data_registro DESC", (demanda.get("area"),)).fetchall()
        query_facts = set(demanda.get("fatos") or [])
        query_docs = set(demanda.get("documentos_apresentados") or []) | set(demanda.get("documentos_pendentes") or [])
        query_tokens = tokens((demanda.get("resumo_fatos") or "") + " " + (demanda.get("questao_juridica") or ""))
        candidates = []
        for case_row in rows:
            case = dict(case_row)
            if case["id"] == excluir_caso_id:
                continue
            summary, facts, docs = _case_data(conn, case)
            case_facts = {fact["chave"] for fact in facts}
            common_facts = query_facts & case_facts
            divergent = case_facts - query_facts
            case_docs = {doc["chave"] for doc in docs}
            common_docs = query_docs & case_docs
            shared_tokens = query_tokens & tokens(case["resumo_fatos"] + " " + case["questao_juridica"])
            score = 2.0 + (3.0 if case["tipo_demanda"] == demanda.get("tipo_demanda") else 0.0)
            score += 2.0 * len(common_facts) - len(divergent) + 0.5 * len(common_docs)
            score += 0.5 * min(len(shared_tokens), 4)
            if score < 4:
                continue
            reasons = ["Mesma área: " + case["area"]]
            if case["tipo_demanda"] == demanda.get("tipo_demanda"):
                reasons.append("Mesmo tipo de demanda: " + case["tipo_demanda"])
            if common_facts:
                descriptions = []
                for key in sorted(common_facts):
                    entry = fato_por_chave(key, case["area"])
                    descriptions.append(entry["descricao"] if entry else key.replace("_", " "))
                reasons.append("Fatos em comum: " + "; ".join(descriptions))
            if common_docs:
                names = []
                for key in sorted(common_docs):
                    entry = documento_por_chave(key, case["area"])
                    names.append(entry["nome"] if entry else key.replace("_", " "))
                reasons.append("Documentos em comum: " + "; ".join(names))
            if shared_tokens:
                reasons.append("Termos em comum no resumo: " + ", ".join(sorted(shared_tokens)))
            for key in sorted(divergent):
                entry = fato_por_chave(key, case["area"])
                description = entry["descricao"] if entry else key.replace("_", " ")
                reasons.append("Fato presente só no caso anterior: " + description)
            case_documents_pending = [doc["chave"] for doc in docs if doc["status"] == "pendente"]
            candidates.append({
                "caso": summary,
                "pontuacao": round(score, 2),
                "grupo": "concluido" if case["situacao"] in ("Concluído", "Arquivado") else "em_andamento",
                "motivos": reasons,
                "fatos_em_comum": sorted(common_facts),
                "documentos_em_comum": sorted(common_docs),
                "documentos_pendentes_no_caso": case_documents_pending,
                "fonte": case["fonte"],
                "inconsistencias": _inconsistencias(case, docs),
                "_fatos_caso": case_facts,
            })

        candidates.sort(key=lambda item: (-item["pontuacao"], item["caso"]["data_registro"]), reverse=False)
        # Stable tie-break: most recent first, after score descending.
        candidates.sort(key=lambda item: item["caso"]["data_registro"], reverse=True)
        candidates.sort(key=lambda item: item["pontuacao"], reverse=True)
        returned = candidates[:8]

        orientation_rows = conn.execute("SELECT * FROM orientacoes WHERE vigente=1 ORDER BY id").fetchall()
        applicable = []
        for row in orientation_rows:
            orientation = serialize_orientation(row)
            if orientation["area"] not in (demanda.get("area"), "Geral"):
                continue
            if orientation["tipo_demanda"] is not None and orientation["tipo_demanda"] != demanda.get("tipo_demanda"):
                continue
            if orientation["fatos_gatilho"] and not set(orientation["fatos_gatilho"]).intersection(query_facts):
                continue
            orientation["motivo"] = (
                f"Aplica-se à categoria {demanda.get('area')}/{demanda.get('tipo_demanda')}"
                if orientation["area"] != "Geral"
                else "Aplica-se a todas as categorias"
            )
            applicable.append(orientation)
        trigger_facts = {
            key for orientation in applicable for key in orientation["fatos_gatilho"]
        }

        orientations_public = [{
            "id": row["id"], "titulo": row["titulo"], "versao": row["versao"],
            "vigente_desde": row["vigente_desde"], "fonte": row["fonte"], "motivo": row["motivo"],
        } for row in applicable]

        comparable_all = []
        for candidate in returned:
            case = candidate["caso"]
            demand_missing = query_facts - candidate["_fatos_caso"]
            if (
                case["area"] == demanda.get("area")
                and case["tipo_demanda"] == demanda.get("tipo_demanda")
                and not (candidate["_fatos_caso"] - query_facts)
                and len(demand_missing) <= 1
                and trigger_facts.issubset(candidate["_fatos_caso"])
            ):
                comparable_all.append(candidate)
        comparable = [
            item for item in comparable_all
            if item["grupo"] == "concluido" and item["caso"]["resultado"] not in (None, "Indeterminado")
        ]
        results = [item["caso"]["resultado"] for item in comparable]
        counts = {
            "concluidos_com_resultado": len(comparable),
            "favoravel": results.count("Favorável"),
            "parcialmente_favoravel": results.count("Parcialmente favorável"),
            "desfavoravel": results.count("Desfavorável"),
            "acordo": results.count("Acordo"),
            "amostra_suficiente": len(comparable) >= 5,
        }
        alerts = []
        if len(comparable) < 3:
            alerts.append(_alert("amostra_pequena", "A amostra comparável é pequena e não permite conclusões; a equipe deve fazer revisão humana."))
        positive = {"Favorável", "Parcialmente favorável"}
        if positive.intersection(results) and "Desfavorável" in results:
            ids = [item["caso"]["id"] for item in comparable if item["caso"]["resultado"] in positive | {"Desfavorável"}]
            alerts.append(_alert("conflito_resultados", "Os casos comparáveis contêm resultados distintos; isso não indica causa e requer revisão humana.", ids))
        inconsistent_ids = [item["caso"]["id"] for item in returned if item["inconsistencias"]]
        if inconsistent_ids:
            alerts.append(_alert("registro_inconsistente", "Há inconsistências nos registros dos casos recuperados; confira os ids listados.", inconsistent_ids))
        missing = []
        if len((demanda.get("resumo_fatos") or "").split()) < 15:
            missing.append("resumo dos fatos com menos de 15 palavras")
        if not query_facts:
            missing.append("fatos")
        if not (demanda.get("documentos_apresentados") or []):
            missing.append("documentos apresentados")
        if missing:
            alerts.append(_alert("informacao_insuficiente", "Informação insuficiente: " + ", ".join(missing) + ".", []))
        if not applicable or all(item["area"] == "Geral" for item in applicable):
            alerts.append(_alert("sem_orientacao", "Nenhuma orientação específica da área ou do tipo foi encontrada; aplica-se apenas a orientação geral.", []))
        context_cases = []
        for candidate in returned:
            candidate = dict(candidate)
            candidate.pop("_fatos_caso", None)
            context_cases.append(candidate)
        return {
            "consulta_em": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
            "demanda": demanda,
            "casos_semelhantes": context_cases,
            "orientacoes": orientations_public,
            "alertas": alerts,
            "requer_revisao_humana": bool(alerts),
            "estatistica_comparavel": counts,
        }
    finally:
        conn.close()
