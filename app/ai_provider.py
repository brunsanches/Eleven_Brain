import json
import os
import re

SYSTEM_ORIENTACAO = """Você é um assistente de apoio à triagem do Departamento Jurídico XI de Agosto, em um protótipo acadêmico com dados 100% sintéticos. Use EXCLUSIVAMENTE o CONTEXTO RECUPERADO (casos anteriores e orientações internas simuladas). Não invente fatos, documentos, fundamentos jurídicos, leis, jurisprudência ou fontes. Não preveja resultado nem probabilidade de êxito e não trate correlação como causa. Toda sugestão deve citar ao menos um id de fonte que esteja no contexto. Se o contexto não sustentar uma sugestão, não a inclua. Se houver poucos casos, conflito entre registros ou informação insuficiente, registre isso em "observacoes" e recomende revisão humana. Escreva em português do Brasil, como itens para revisão da equipe. Responda apenas com JSON válido no formato: {"informacoes_a_confirmar":[{"texto":"...","fontes":["ID"],"confianca":"sustentado|parcial"}],"documentos_a_solicitar":[...],"proximos_passos":[...],"observacoes":[...]}"""

USER_ORIENTACAO = """DEMANDA:
{demanda}

CONTEXTO RECUPERADO:
{contexto}

SUGESTÕES BASE GERADAS POR REGRAS (você pode reescrever, priorizar ou complementar, sempre mantendo fontes válidas):
{base}"""

SYSTEM_MINUTA = """Você revisa minutas FICTÍCIAS de petição inicial em um protótipo acadêmico do Departamento Jurídico XI de Agosto (dados 100% sintéticos). Aponte possíveis lacunas, inconsistências com a triagem ou itens que merecem conferência, usando EXCLUSIVAMENTE a DEMANDA, a MINUTA e o CONTEXTO RECUPERADO. Não invente fatos, documentos, fundamentos jurídicos, leis, jurisprudência ou fontes. Não reescreva a peça e não dê instruções para protocolar. Cada apontamento deve citar ao menos um id de fonte do contexto. Responda apenas com JSON válido no formato: {"apontamentos":[{"categoria":"lacuna|inconsistencia|conferir","texto":"...","trecho":"trecho literal da minuta ou null","fontes":["ID"]}]}"""

USER_MINUTA = """DEMANDA:
{demanda}

MINUTA:
{minuta}

CONTEXTO RECUPERADO:
{contexto}

APONTAMENTOS BASE GERADOS POR REGRAS:
{base}"""

DEFAULT_MODEL_ID = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
RETRY_INSTRUCTION = "\n\nIMPORTANTE: responda de forma concisa (no máximo 6 itens por lista, textos curtos) e apenas com JSON válido."


def ai_enabled():
    return os.environ.get("AI_PROVIDER", "").strip().lower() == "bedrock"


def model_id():
    return os.environ.get("BEDROCK_MODEL_ID", DEFAULT_MODEL_ID)


def region_name():
    return os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"


def status():
    enabled = ai_enabled()
    return {
        "modo": "ia" if enabled else "demonstracao",
        "provedor": "bedrock" if enabled else None,
        "modelo": model_id() if enabled else None,
        "aviso": "Sugestões geradas por IA devem ser revisadas pela equipe." if enabled
        else "Demonstração com regras determinísticas e dados sintéticos.",
    }


def _client():
    try:
        import boto3
        from botocore.config import Config
    except ImportError as exc:
        raise RuntimeError("boto3 não está instalado") from exc
    return boto3.client(
        "bedrock-runtime",
        region_name=region_name(),
        config=Config(connect_timeout=10, read_timeout=45, retries={"max_attempts": 1}),
    )


def converse(system, user):
    return _client().converse(
        modelId=model_id(),
        system=[{"text": system}],
        messages=[{"role": "user", "content": [{"text": user}]}],
        inferenceConfig={"maxTokens": 4096, "temperature": 0},
    )


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def compact_context(context):
    from app.db import get_connection, serialize_orientation

    cases = []
    case_ids = [entry["caso"]["id"] for entry in context.get("casos_semelhantes", [])]
    conn = get_connection()
    try:
        fact_map = {}
        document_map = {}
        if case_ids:
            placeholders = ",".join("?" for _ in case_ids)
            for row in conn.execute(
                f"SELECT caso_id,chave,descricao FROM fatos WHERE caso_id IN ({placeholders}) ORDER BY id",
                case_ids,
            ):
                fact_map.setdefault(row["caso_id"], []).append({"chave": row["chave"], "descricao": row["descricao"]})
            for row in conn.execute(
                f"SELECT caso_id,chave,nome,status FROM documentos WHERE caso_id IN ({placeholders}) ORDER BY id",
                case_ids,
            ):
                document_map.setdefault(row["caso_id"], []).append({
                    "chave": row["chave"], "nome": row["nome"], "status": row["status"],
                })
        orientation_ids = [item["id"] for item in context.get("orientacoes", [])]
        orientations_by_id = {}
        if orientation_ids:
            placeholders = ",".join("?" for _ in orientation_ids)
            orientations_by_id = {
                item["id"]: serialize_orientation(item)
                for item in conn.execute(
                    f"SELECT * FROM orientacoes WHERE id IN ({placeholders})", orientation_ids,
                )
            }
    finally:
        conn.close()
    for entry in context.get("casos_semelhantes", []):
        case = entry["caso"]
        cases.append({
            "id": case["id"], "area": case["area"], "tipo": case["tipo_demanda"],
            "resumo": case["resumo_fatos"], "situacao": case["situacao"],
            "resultado": case["resultado"], "encaminhamento": case["encaminhamento"],
            "fatos": fact_map.get(case["id"], []),
            "documentos": document_map.get(case["id"], []),
            "motivos": entry["motivos"],
        })
    orientations = []
    for orientation in context.get("orientacoes", []):
        details = orientations_by_id.get(orientation["id"], {})
        orientations.append({
            "id": orientation["id"], "titulo": orientation["titulo"],
            "texto": details.get("texto", ""),
            "documentos_exigidos": details.get("documentos_exigidos", []),
            "informacoes_confirmar": details.get("informacoes_confirmar", []),
            "proximos_passos": details.get("proximos_passos", []),
        })
    return {"casos": cases, "orientacoes": orientations, "alertas": context.get("alertas", [])}


def _response_text(response):
    if isinstance(response, str):
        return response
    if isinstance(response, dict) and "output" not in response:
        return json.dumps(response, ensure_ascii=False)
    blocks = response.get("output", {}).get("message", {}).get("content", [])
    return "\n".join(block.get("text", "") for block in blocks if isinstance(block, dict))


def _parse(response):
    text = _response_text(response).strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE)
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end >= start:
        text = text[start:end + 1]
    text = re.sub(r",\s*([}\]])", r"\1", text)
    return json.loads(text)


def request_suggestions(kind, demanda, contexto, base, minuta=None):
    if kind == "orientacao":
        system = SYSTEM_ORIENTACAO
        user = USER_ORIENTACAO.format(
            demanda=_json(demanda), contexto=_json(compact_context(contexto)), base=_json(base),
        )
    else:
        system = SYSTEM_MINUTA
        user = USER_MINUTA.format(
            demanda=_json(demanda), minuta=_json(minuta),
            contexto=_json(compact_context(contexto)), base=_json(base),
        )
    response = converse(system, user)
    should_retry = isinstance(response, dict) and response.get("stopReason") == "max_tokens"
    if not should_retry:
        try:
            return _parse(response)
        except json.JSONDecodeError:
            should_retry = True
    if should_retry:
        return _parse(converse(system, user + RETRY_INSTRUCTION))


def _source_map(context):
    result = {}
    for case in context.get("casos_semelhantes", []):
        identifier = case["caso"]["id"]
        result[identifier] = {"tipo": "caso", "rotulo": f"Caso {identifier}"}
    for orientation in context.get("orientacoes", []):
        identifier = orientation["id"]
        result[identifier] = {
            "tipo": "orientacao",
            "rotulo": f"Orientação {identifier} — {orientation['titulo']}",
        }
    return result


def _valid_sources(item, allowed):
    ids = item.get("fontes", [])
    if not isinstance(ids, list) or not ids or any(not isinstance(value, str) or value not in allowed for value in ids):
        return []
    return [{"id": value, **allowed[value]} for value in dict.fromkeys(ids)]


def validate_ai_result(kind, ai_result, context, deterministic):
    allowed = _source_map(context)
    if kind == "orientacao":
        mapping = {
            "informacoes_a_confirmar": "informacoes_a_confirmar",
            "documentos_a_solicitar": "documentos_a_solicitar",
            "proximos_passos": "proximos_passos",
            "observacoes": "observacoes",
        }
        result = {}
        for key, base_key in mapping.items():
            valid = []
            for item in ai_result.get(key, []) if isinstance(ai_result, dict) else []:
                if not isinstance(item, dict) or not item.get("texto"):
                    continue
                sources = _valid_sources(item, allowed)
                if not sources:
                    continue
                valid.append({
                    "texto": str(item["texto"]), "fontes": sources,
                    "confianca": "parcial" if item.get("confianca") == "parcial" else "sustentado",
                })
            result[key] = valid or deterministic[base_key]
        return result

    valid = []
    allowed_categories = {"lacuna", "inconsistencia", "conferir"}
    for item in ai_result.get("apontamentos", []) if isinstance(ai_result, dict) else []:
        if not isinstance(item, dict) or not item.get("texto") or item.get("categoria") not in allowed_categories:
            continue
        sources = _valid_sources(item, allowed)
        if not sources:
            continue
        trecho = item.get("trecho")
        valid.append({
            "categoria": item["categoria"], "texto": str(item["texto"]),
            "trecho": str(trecho) if trecho is not None else None, "fontes": sources,
        })
    return valid or deterministic
