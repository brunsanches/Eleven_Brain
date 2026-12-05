import json
import unicodedata

from app import ai_provider
from app.generation import revisar_minuta
from app.vocabulario import documento_por_chave, documentos_catalogo, fato_por_chave


AVISO_SIMULADOR = (
    "Simulação educacional: o Simulador de Juiz não é juiz, não prevê decisões e não substitui "
    "a avaliação de advogado(a) ou supervisor(a)."
)
MAX_PERGUNTAS = ai_provider.MAX_PERGUNTAS


def _norm(value):
    text = unicodedata.normalize("NFD", (value or "").lower())
    return "".join(char for char in text if unicodedata.category(char) != "Mn")


def _contains(text, words):
    normalized = _norm(text)
    return any(_norm(word) in normalized for word in words if word)


def elementos_do_caso(case):
    elements = []
    fact_codes = {}
    document_codes = {}
    orientation_codes = {}
    for index, fact in enumerate(case.get("fatos", []), 1):
        code = f"F{index}"
        fact_codes[fact["id"]] = code
        elements.append({"codigo": code, "rotulo": fact["descricao"], "texto": fact["descricao"]})
    for index, document in enumerate(case.get("documentos", []), 1):
        code = f"D{index}"
        document_codes[document["id"]] = code
        status = "apresentado" if document["status"] == "apresentado" else "pendente"
        label = f"Documento {status}: {document['nome']}"
        elements.append({"codigo": code, "rotulo": label, "texto": label})
    for code, label, text in (
        ("Q", "Questão jurídica", case.get("questao_juridica") or "Não informada"),
        ("R", "Resumo dos fatos", case.get("resumo_fatos") or "Não informado"),
        ("E", "Encaminhamento", case.get("encaminhamento") or "Não informado"),
        ("S", "Situação e resultado", f"{case.get('situacao') or 'Não informada'}; resultado: {case.get('resultado') or 'não registrado'}"),
    ):
        elements.append({"codigo": code, "rotulo": label, "texto": text})
    minute_codes = {}
    for index, minute in enumerate(case.get("minutas", []), 1):
        code = f"M{index}"
        minute_codes[minute["id"]] = code
        elements.append({"codigo": code, "rotulo": f"Minuta {index}", "texto": minute["texto"]})
    for orientation in case.get("orientacoes_aplicaveis", []):
        code = orientation["id"]
        orientation_codes[code] = code
        elements.append({
            "codigo": code, "rotulo": f"Orientação {code} — {orientation['titulo']}",
            "texto": orientation.get("texto", orientation["titulo"]),
        })
    return elements, fact_codes, document_codes, minute_codes, orientation_codes


def _full_orientations(case):
    from app.db import connect_readonly, serialize_orientation

    ids = [item["id"] for item in case.get("orientacoes_aplicaveis", [])]
    if not ids:
        return []
    conn = connect_readonly()
    try:
        marks = ",".join("?" for _ in ids)
        return [serialize_orientation(row) for row in conn.execute(
            f"SELECT * FROM orientacoes WHERE id IN ({marks}) ORDER BY id", ids,
        ).fetchall()]
    finally:
        conn.close()


def _question(pergunta, motivacao, references, insufficient=False):
    return {
        "pergunta": pergunta,
        "motivacao": motivacao,
        "referencias": list(dict.fromkeys(references)),
        "informacao_insuficiente": insufficient,
    }


def _is_concluded(case):
    return case.get("situacao") in ("Concluído", "Arquivado")


def _interleave_questions(categories):
    positions = [0] * len(categories)
    questions = []
    while any(position < len(category) for position, category in zip(positions, categories)):
        added = False
        for index, category in enumerate(categories):
            if index == len(categories) - 1 and positions[0] < len(categories[0]):
                continue
            if positions[index] < len(category):
                questions.append(category[positions[index]])
                positions[index] += 1
                added = True
        if not added:
            break
    return questions


def _question_bank(case, elements, fact_codes, document_codes, minute_codes, orientation_codes):
    pending_questions = []
    inconsistency_questions = []
    minute_questions = []
    fact_questions = []
    legal_questions = []
    checklist_questions = []
    for doc in case.get("documentos", []):
        if doc["status"] != "pendente":
            continue
        code = document_codes[doc["id"]]
        pending_questions.append(_question(
            f"O documento {doc['nome']} consta como pendente. Como a parte pretende comprovar esse ponto sem ele, ou quando ele será apresentado?",
            f"O registro identifica {doc['nome']} como pendente.",
            [code],
        ))

    if _is_concluded(case) and case.get("resultado") is None:
        inconsistency_questions.append(_question(
            "O caso está concluído, mas não há resultado registrado. Qual informação permite esclarecer essa lacuna?",
            "A situação do caso está concluída, enquanto o resultado não foi informado.",
            ["S"],
        ))
    elif not _is_concluded(case) and case.get("resultado") is not None:
        inconsistency_questions.append(_question(
            "O caso ainda não está concluído, mas há um resultado registrado. Como a equipe deve esclarecer essa divergência?",
            "A situação e o resultado registrados não estão alinhados.",
            ["S"],
        ))
    duplicate_keys = {}
    for doc in case.get("documentos", []):
        duplicate_keys.setdefault(doc["chave"], {}).setdefault(doc["status"], []).append(doc)
    for docs in duplicate_keys.values():
        if "apresentado" in docs and "pendente" in docs:
            refs = ["S"] + [document_codes[item["id"]] for item in docs["apresentado"] + docs["pendente"]]
            inconsistency_questions.append(_question(
                "O mesmo documento consta como apresentado e pendente. Qual registro deve ser confirmado?",
                "Há dois estados diferentes para o mesmo documento no cadastro.",
                refs,
            ))

    orientations = _full_orientations(case)
    review_context = {
        "casos_semelhantes": [],
        "orientacoes": orientations,
    }
    demand = {
        "area": case["area"],
        "tipo_demanda": case["tipo_demanda"],
        "resumo_fatos": case["resumo_fatos"],
        "questao_juridica": case["questao_juridica"],
        "fatos": [item["chave"] for item in case.get("fatos", [])],
        "documentos_apresentados": [item["chave"] for item in case.get("documentos", []) if item["status"] == "apresentado"],
        "documentos_pendentes": [item["chave"] for item in case.get("documentos", []) if item["status"] == "pendente"],
    }
    for minute in case.get("minutas", []):
        minute_code = minute_codes[minute["id"]]
        findings = revisar_minuta(demand, minute["texto"], review_context)
        for finding in findings:
            refs = [minute_code]
            for source in finding.get("fontes", []):
                if source["tipo"] == "orientacao" and source["id"] in orientation_codes:
                    refs.append(orientation_codes[source["id"]])
            match_text = _norm(finding["texto"])
            for doc in case.get("documentos", []):
                vocab = documento_por_chave(doc["chave"], case["area"])
                if vocab and _contains(match_text, vocab["palavras_chave"]):
                    refs.append(document_codes[doc["id"]])
            for fact in case.get("fatos", []):
                vocab = fato_por_chave(fact["chave"], case["area"])
                if vocab and _contains(match_text, vocab["palavras_chave"]):
                    refs.append(fact_codes[fact["id"]])
            minute_questions.append(_question(
                f"A minuta registra: “{finding['texto']}”. Como você conferiria ou esclareceria esse ponto?",
                f"O apontamento foi identificado na {minute_code} e merece conferência antes de qualquer uso.",
                refs,
            ))

    all_documents = documentos_catalogo(case["area"])
    for fact in case.get("fatos", []):
        code = fact_codes[fact["id"]]
        related = []
        fact_vocab = fato_por_chave(fact["chave"], case["area"])
        fact_words = fact_vocab["palavras_chave"] if fact_vocab else [fact["descricao"]]
        for doc in case.get("documentos", []):
            if doc["status"] != "apresentado":
                continue
            doc_vocab = next((item for item in all_documents if item["chave"] == doc["chave"]), None)
            if doc_vocab and any(_norm(word) in _norm(" ".join(fact_words)) for word in doc_vocab["palavras_chave"]):
                related.append(document_codes[doc["id"]])
        detail = "Há documento apresentado relacionado no registro." if related else "Não há documento apresentado relacionado registrado."
        fact_questions.append(_question(
            f"Qual documento do processo comprova que {fact['descricao'].lower()}?",
            detail,
            [code] + related,
            insufficient=not related,
        ))

    legal_questions.append(_question(
        "Qual é exatamente o pedido e em que fato ele se apoia?",
        "A pergunta jurídica e o resumo dos fatos delimitam o que precisa ser explicado.",
        ["Q", "R"],
        insufficient=not bool(case.get("questao_juridica") and case.get("resumo_fatos")),
    ))

    case_text = " ".join(
        [case.get("resumo_fatos", ""), case.get("questao_juridica", ""), case.get("encaminhamento", "")]
        + [item["descricao"] for item in case.get("fatos", [])]
        + [item["nome"] for item in case.get("documentos", [])]
        + [item["texto"] for item in case.get("minutas", [])]
    )
    for orientation in orientations:
        for checklist in orientation["checklist_peticao"]:
            if _contains(case_text, checklist["palavras_chave"]):
                continue
            checklist_questions.append(_question(
                f"Como você verificaria o item “{checklist['item']}” antes de avançar?",
                f"A orientação interna {orientation['id']} lista esse item no checklist, mas ele não foi localizado nos dados do caso.",
                [orientation_codes[orientation["id"]]],
                insufficient=True,
            ))
    return _interleave_questions([
        pending_questions, inconsistency_questions, minute_questions,
        fact_questions, legal_questions, checklist_questions,
    ])


def _comment_on_answer(answer, case):
    if not answer:
        return None
    if len(answer) < 20:
        return "Resposta breve; numa audiência seria esperado detalhar fatos e indicar o documento correspondente."
    documents = documentos_catalogo(case["area"])
    registered = {doc["chave"]: doc for doc in case.get("documentos", [])}
    answer_normalized = _norm(answer)
    mentioned = [doc for doc in documents if _norm(doc["nome"]) in answer_normalized]
    for document in mentioned:
        same = registered.get(document["chave"])
        if same and same["status"] == "pendente":
            return f"A resposta cita {document['nome']}, que está registrado como pendente neste processo; confirme antes de usá-lo."
        if not same:
            return f"A resposta cita {document['nome']}, que não está registrado neste processo; confirme antes de usá-lo."
    return "Resposta registrada. Confira se cada afirmação tem apoio em fato ou documento do processo."


def _case_source(case_id):
    return {"tipo": "caso", "id": case_id, "rotulo": f"Caso {case_id}"}


def _make_message(case, answer, references, pergunta="", motivacao="", insufficient=False, ended=False):
    valid_codes = {item["codigo"]: item["rotulo"] for item in references["elements"]}
    codes = [code for code in references.get("codes", []) if code in valid_codes]
    sources = [_case_source(case["id"])]
    for code in codes:
        if code in references["orientations"]:
            source = next((item for item in case.get("orientacoes_aplicaveis", []) if item["id"] == code), None)
            if source:
                sources.append({
                    "tipo": "orientacao", "id": code,
                    "rotulo": f"Orientação {code} — {source['titulo']}",
                })
    return {
        "papel": "juiz",
        "comentario_resposta": answer,
        "pergunta": pergunta,
        "motivacao": motivacao,
        "referencias": [{"codigo": code, "rotulo": valid_codes[code]} for code in codes],
        "fontes": sources,
        "informacao_insuficiente": bool(insufficient),
        "encerrada": bool(ended),
    }


def _ending_comment(historico, case):
    questions = [item["texto"] for item in historico if item["papel"] == "juiz" and item["texto"]]
    base = _comment_on_answer(
        next((item["texto"] for item in reversed(historico) if item["papel"] == "estagiario"), ""),
        case,
    )
    points = " · ".join(questions[-6:])
    summary = "Pontos para preparar: " + points if points else "Pontos para preparar: revisar os fatos e documentos registrados."
    return f"{base} {summary}" if base else summary


def _history(body):
    history = body.get("historico", [])
    if not isinstance(history, list):
        raise ValueError("Histórico inválido")
    cleaned = []
    for entry in history[-20:]:
        if not isinstance(entry, dict) or entry.get("papel") not in ("juiz", "estagiario") or not isinstance(entry.get("texto"), str):
            raise ValueError("Histórico inválido")
        cleaned.append({"papel": entry["papel"], "texto": entry["texto"][:2000]})
    return cleaned


def simulate(case, body, allow_ai=True, quota_failure=None):
    history = _history(body)
    previous_questions = sum(item["papel"] == "juiz" for item in history)
    last_answer = next((item["texto"] for item in reversed(history) if item["papel"] == "estagiario"), "")
    elements, fact_codes, document_codes, minute_codes, orientation_codes = elementos_do_caso(case)
    code_state = {
        "elements": elements,
        "orientations": orientation_codes,
        "codes": [],
    }
    should_end = bool(body.get("encerrar")) or previous_questions >= MAX_PERGUNTAS

    if ai_provider.ai_enabled() and allow_ai:
        try:
            from app.ai_provider import (
                INSTRUCAO_ENCERRAR, INSTRUCAO_INICIAR, INSTRUCAO_RESPONDER,
                SYSTEM_SIMULADOR, USER_SIMULADOR,
            )

            if should_end:
                instruction = INSTRUCAO_ENCERRAR
            elif previous_questions:
                instruction = INSTRUCAO_RESPONDER
            else:
                instruction = INSTRUCAO_INICIAR
            process = {
                key: case.get(key) for key in (
                    "id", "area", "tipo_demanda", "resumo_fatos", "questao_juridica",
                    "encaminhamento", "situacao", "resultado",
                )
            }
            fontes = [
                {"id": item["id"], "titulo": item["titulo"], "texto": item.get("texto", "")}
                for item in _full_orientations(case)
            ]
            prompt = USER_SIMULADOR.format(
                processo=json.dumps(process, ensure_ascii=False, separators=(",", ":")),
                elementos=json.dumps(elements, ensure_ascii=False, separators=(",", ":")),
                fontes=json.dumps(fontes, ensure_ascii=False, separators=(",", ":")),
                historico=json.dumps(history, ensure_ascii=False, separators=(",", ":")),
                n_perguntas=previous_questions, max_perguntas=MAX_PERGUNTAS,
                instrucao=instruction,
            )
            generated = ai_provider.request_json(SYSTEM_SIMULADOR, prompt)
            if not isinstance(generated, dict):
                raise ValueError("Resposta inválida do modelo")
            if should_end or generated.get("encerrar") is True:
                generated_comment = generated.get("comentario_resposta")
                comment = generated_comment if isinstance(generated_comment, str) and generated_comment else _ending_comment(history, case)
                message = _make_message(
                    case, comment, {**code_state, "codes": []}, ended=True,
                    insufficient=generated.get("informacao_insuficiente") is True,
                )
                return {
                    "modo": "ia", "falha_ia": None, "aviso": AVISO_SIMULADOR,
                    "caso_id": case["id"], "perguntas_feitas": previous_questions,
                    "max_perguntas": MAX_PERGUNTAS, "mensagem": message,
                }
            question = generated.get("pergunta")
            if not isinstance(question, str) or not question.strip():
                raise ValueError("O modelo não retornou uma pergunta")
            raw_codes = generated.get("referencias", [])
            codes = [code for code in raw_codes if isinstance(code, str)] if isinstance(raw_codes, list) else []
            code_state["codes"] = list(dict.fromkeys(
                code for code in codes if code in {item["codigo"] for item in elements}
            ))
            comment = generated.get("comentario_resposta")
            if not isinstance(comment, str):
                comment = None
            motivation = generated.get("motivacao")
            if not isinstance(motivation, str):
                motivation = ""
            message = _make_message(
                case, comment, code_state, question.strip(), motivation,
                generated.get("informacao_insuficiente") is True, False,
            )
            return {
                "modo": "ia", "falha_ia": None, "aviso": AVISO_SIMULADOR,
                "caso_id": case["id"], "perguntas_feitas": previous_questions + 1,
                "max_perguntas": MAX_PERGUNTAS, "mensagem": message,
            }
        except Exception as exc:
            failure = (str(exc).strip() or exc.__class__.__name__)[:180]
            return _simulate_rules(case, body, history, previous_questions, elements, fact_codes, document_codes, minute_codes, orientation_codes, failure)

    return _simulate_rules(
        case, body, history, previous_questions, elements, fact_codes, document_codes,
        minute_codes, orientation_codes, quota_failure,
    )


def _simulate_rules(case, body, history, previous_questions, elements, fact_codes, document_codes, minute_codes, orientation_codes, failure):
    state = {"elements": elements, "orientations": orientation_codes, "codes": []}
    should_end = bool(body.get("encerrar")) or previous_questions >= MAX_PERGUNTAS
    if should_end:
        message = _make_message(
            case, _ending_comment(history, case), state, ended=True,
        )
        return {
            "modo": "demonstracao", "falha_ia": failure, "aviso": AVISO_SIMULADOR,
            "caso_id": case["id"], "perguntas_feitas": previous_questions,
            "max_perguntas": MAX_PERGUNTAS, "mensagem": message,
        }
    bank = _question_bank(case, elements, fact_codes, document_codes, minute_codes, orientation_codes)
    index = previous_questions
    if index >= len(bank) or index >= MAX_PERGUNTAS:
        message = _make_message(
            case,
            "Não há informação suficiente no processo para formular outra pergunta útil.",
            state, motivacao="Os elementos disponíveis já foram percorridos ou não sustentam uma nova pergunta.",
            insufficient=True, ended=True,
        )
        return {
            "modo": "demonstracao", "falha_ia": failure, "aviso": AVISO_SIMULADOR,
            "caso_id": case["id"], "perguntas_feitas": previous_questions,
            "max_perguntas": MAX_PERGUNTAS, "mensagem": message,
        }
    item = bank[index]
    state["codes"] = item["referencias"]
    message = _make_message(
        case, _comment_on_answer(
            next((entry["texto"] for entry in reversed(history) if entry["papel"] == "estagiario"), ""),
            case,
        ), state, item["pergunta"], item["motivacao"], item["informacao_insuficiente"], False,
    )
    return {
        "modo": "demonstracao", "falha_ia": failure, "aviso": AVISO_SIMULADOR,
        "caso_id": case["id"], "perguntas_feitas": previous_questions + 1,
        "max_perguntas": MAX_PERGUNTAS, "mensagem": message,
    }
