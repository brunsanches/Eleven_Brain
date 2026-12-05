import re
import secrets
import unicodedata
from collections import deque
from contextlib import asynccontextmanager
from copy import deepcopy
from datetime import date
from pathlib import Path
from threading import Lock
from time import monotonic

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import ai_provider
from app.db import (
    case_responsaveis, connect, connect_readonly, get_connection, init_db, rebuild_case_relations,
    rebuild_case_responsible_relations,
    replace_case_responsaveis, senha_valida, serialize_orientation,
)
from app.generation import gerar_orientacao, revisar_minuta
from app.indicators import calcular_indicadores
from app.retrieval import recuperar_contexto
from app.seed_data import DEMO_ALTERACOES, DEMO_DEMANDA, DEMO_MINUTA
from app.simulador import simulate as simulate_judge
from app.vocabulario import (
    AREAS, RESULTADOS, SITUACOES, TIPOS, documento_por_chave, documentos_catalogo,
    fato_por_chave, fatos_catalogo, vocabulario_publico,
)


@asynccontextmanager
async def lifespan(_app):
    init_db()
    yield


app = FastAPI(
    title="ELEVEN BRAIN", description="Hub de conhecimento sintético do DJ XI de Agosto",
    lifespan=lifespan,
)
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
PUBLIC_API_PATHS = {"/api/login", "/api/logout", "/api/me", "/api/status"}
LOGIN_RATE_LIMIT = 10
LOGIN_RATE_WINDOW_S = 600
_login_attempts: dict[str, deque] = {}
_login_attempts_lock = Lock()


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse(STATIC_DIR / "favicon.svg", media_type="image/svg+xml")


def _login_throttled(client_ip):
    now = monotonic()
    with _login_attempts_lock:
        attempts = _login_attempts.setdefault(client_ip, deque())
        while attempts and attempts[0] <= now - LOGIN_RATE_WINDOW_S:
            attempts.popleft()
        return len(attempts) >= LOGIN_RATE_LIMIT


def _record_login_failure(client_ip):
    now = monotonic()
    with _login_attempts_lock:
        attempts = _login_attempts.setdefault(client_ip, deque())
        while attempts and attempts[0] <= now - LOGIN_RATE_WINDOW_S:
            attempts.popleft()
        attempts.append(now)


def reset_login_throttling():
    with _login_attempts_lock:
        _login_attempts.clear()


@app.middleware("http")
async def require_demo_login(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path not in PUBLIC_API_PATHS:
        token = request.cookies.get("eb_sessao")
        user = None
        if token:
            conn = connect()
            try:
                row = conn.execute(
                    """SELECT u.id,u.nome FROM sessoes s JOIN usuarios u ON u.id=s.usuario_id
                       WHERE s.token=? AND u.ativo=1""",
                    (token,),
                ).fetchone()
                user = dict(row) if row else None
            finally:
                conn.close()
        if not user:
            return JSONResponse(status_code=401, content={"detail": "Faça login para continuar"})
        request.state.user = user
    return await call_next(request)


def _case_summary(row, conn):
    return {**{key: row[key] for key in (
        "id", "area", "tipo_demanda", "resumo_fatos", "situacao", "resultado",
        "encaminhamento", "data_registro", "fonte",
    )}, "responsaveis": case_responsaveis(conn, row["id"])}


def _case_full(conn, case_id):
    row = conn.execute("SELECT * FROM casos WHERE id=?", (case_id,)).fetchone()
    if not row:
        return None
    case = dict(row)
    facts = [dict(item) for item in conn.execute(
        "SELECT id,chave,descricao FROM fatos WHERE caso_id=? ORDER BY id", (case_id,)
    )]
    docs = [dict(item) for item in conn.execute(
        "SELECT id,chave,nome,status FROM documentos WHERE caso_id=? ORDER BY id", (case_id,)
    )]
    minutes = [dict(item) for item in conn.execute(
        "SELECT id,caso_id,texto,criado_em FROM minutas WHERE caso_id=? ORDER BY criado_em", (case_id,)
    )]
    relations = [dict(item) for item in conn.execute(
        """SELECT * FROM relacoes WHERE (origem_tipo='caso' AND origem_id=?)
           OR (destino_tipo='caso' AND destino_id=?) ORDER BY id""",
        (case_id, case_id),
    )]
    fact_keys = [fact["chave"] for fact in facts]
    orientations = conn.execute("SELECT * FROM orientacoes WHERE vigente=1 ORDER BY id").fetchall()
    applicable = []
    for item in orientations:
        orientation = serialize_orientation(item)
        if orientation["area"] not in (case["area"], "Geral"):
            continue
        if orientation["tipo_demanda"] and orientation["tipo_demanda"] != case["tipo_demanda"]:
            continue
        if orientation["fatos_gatilho"] and not set(orientation["fatos_gatilho"]).intersection(fact_keys):
            continue
        applicable.append({"id": orientation["id"], "titulo": orientation["titulo"]})
    case.update({
        "fatos": facts, "documentos": docs, "minutas": minutes,
        "relacoes": relations, "orientacoes_aplicaveis": applicable,
        "responsaveis": case_responsaveis(conn, case_id),
    })
    return case


def _valid_case_body(body):
    area = body.get("area")
    tipo = body.get("tipo_demanda")
    situacao = body.get("situacao")
    resultado = body.get("resultado")
    if area not in AREAS:
        raise HTTPException(422, "Área inválida")
    if tipo not in TIPOS.get(area, []):
        raise HTTPException(422, "Tipo de demanda inválido para a área")
    if situacao not in SITUACOES:
        raise HTTPException(422, "Situação inválida")
    if resultado is not None and resultado not in RESULTADOS:
        raise HTTPException(422, "Resultado inválido")
    for field in ("resumo_fatos", "questao_juridica"):
        if not isinstance(body.get(field), str) or not body[field].strip():
            raise HTTPException(422, f"Campo obrigatório: {field}")
    facts = body.get("fatos") or []
    if not isinstance(facts, list) or any(not fato_por_chave(key, area) for key in facts):
        raise HTTPException(422, "Fato inválido para a área")
    documents_presented = body.get("documentos_apresentados") or []
    documents_pending = body.get("documentos_pendentes") or []
    if not isinstance(documents_presented, list) or not isinstance(documents_pending, list):
        raise HTTPException(422, "Documentos devem ser listas de chaves")
    if any(not documento_por_chave(key, area) for key in documents_presented + documents_pending):
        raise HTTPException(422, "Documento inválido para a área")
    if not isinstance(body.get("fatos_livres") or [], list):
        raise HTTPException(422, "fatos_livres deve ser uma lista")
    responsaveis = None
    if "responsaveis" in body:
        responsaveis = body["responsaveis"]
        if not isinstance(responsaveis, list) or any(not isinstance(value, str) for value in responsaveis):
            raise HTTPException(422, "Responsável inválido")
        responsaveis = list(dict.fromkeys(responsaveis))
        if responsaveis:
            conn = get_connection()
            try:
                found = {
                    row["id"] for row in conn.execute(
                        f"SELECT id FROM usuarios WHERE id IN ({','.join('?' for _ in responsaveis)})",
                        responsaveis,
                    )
                }
            finally:
                conn.close()
            if found != set(responsaveis):
                raise HTTPException(422, "Responsável inválido")
    return {
        "area": area, "tipo_demanda": tipo, "resumo_fatos": body["resumo_fatos"].strip(),
        "questao_juridica": body["questao_juridica"].strip(),
        "encaminhamento": body.get("encaminhamento") or "",
        "situacao": situacao, "resultado": resultado,
        "fatos": list(dict.fromkeys(facts)),
        "fatos_livres": [str(item).strip() for item in (body.get("fatos_livres") or []) if str(item).strip()],
        "documentos_apresentados": list(dict.fromkeys(documents_presented)),
        "documentos_pendentes": list(dict.fromkeys(documents_pending)),
        "responsaveis": responsaveis,
    }


def _save_case(body, case_id=None):
    payload = _valid_case_body(body)
    conn = get_connection()
    try:
        if case_id:
            if not conn.execute("SELECT 1 FROM casos WHERE id=?", (case_id,)).fetchone():
                raise HTTPException(404, "Caso não encontrado")
            identifier = case_id
            source = "Cadastro no ELEVEN BRAIN (sintético)"
            registered = conn.execute("SELECT data_registro FROM casos WHERE id=?", (case_id,)).fetchone()[0]
        else:
            max_suffix = 0
            for row in conn.execute("SELECT id FROM casos WHERE id LIKE 'DJ-SINT-%'"):
                match = re.search(r"(\d+)$", row["id"])
                if match:
                    max_suffix = max(max_suffix, int(match.group(1)))
            identifier = f"DJ-SINT-{max_suffix + 1:04d}"
            source = "Cadastro no ELEVEN BRAIN (sintético)"
            registered = date.today().isoformat()
        fields = (
            payload["area"], payload["tipo_demanda"], payload["resumo_fatos"],
            payload["questao_juridica"], payload["encaminhamento"], payload["situacao"],
            payload["resultado"], source, registered, "Estagiário(a) fictício(a)",
        )
        if case_id:
            conn.execute(
                """UPDATE casos SET area=?,tipo_demanda=?,resumo_fatos=?,questao_juridica=?,
                   encaminhamento=?,situacao=?,resultado=?,fonte=?,data_registro=?,responsavel=?,sintetico=1
                   WHERE id=?""",
                (*fields, identifier),
            )
        else:
            conn.execute(
                """INSERT INTO casos
                (id,area,tipo_demanda,resumo_fatos,questao_juridica,encaminhamento,situacao,
                 resultado,fonte,data_registro,responsavel,sintetico)
                 VALUES (?,?,?,?,?,?,?,?,?,?,?,1)""",
                (identifier, *fields),
            )
        conn.execute("DELETE FROM fatos WHERE caso_id=?", (identifier,))
        conn.execute("DELETE FROM documentos WHERE caso_id=?", (identifier,))
        for key in payload["fatos"]:
            entry = fato_por_chave(key, payload["area"])
            conn.execute(
                "INSERT INTO fatos(caso_id,chave,descricao) VALUES (?,?,?)",
                (identifier, key, entry["descricao"]),
            )
        for text in payload["fatos_livres"]:
            conn.execute(
                "INSERT INTO fatos(caso_id,chave,descricao) VALUES (?,?,?)",
                (identifier, "livre", text),
            )
        for key, status in (
            [(key, "apresentado") for key in payload["documentos_apresentados"]]
            + [(key, "pendente") for key in payload["documentos_pendentes"]]
        ):
            entry = documento_por_chave(key, payload["area"])
            conn.execute(
                "INSERT INTO documentos(caso_id,chave,nome,status) VALUES (?,?,?,?)",
                (identifier, key, entry["nome"], status),
            )
        if payload["responsaveis"] is not None:
            replace_case_responsaveis(conn, identifier, payload["responsaveis"])
        rebuild_case_relations(conn)
        conn.commit()
        return _case_full(conn, identifier)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _normalize_search(text):
    normalized = unicodedata.normalize("NFD", (text or "").lower())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


@app.get("/api/status")
def api_status():
    return ai_provider.status()


@app.post("/api/login")
def api_login(body: dict, request: Request, response: Response):
    client_ip = request.client.host if request.client else "unknown"
    if _login_throttled(client_ip):
        raise HTTPException(429, "Muitas tentativas de login. Aguarde alguns minutos.")
    username = body.get("usuario")
    password = body.get("senha")
    if not isinstance(username, str) or not isinstance(password, str):
        _record_login_failure(client_ip)
        raise HTTPException(401, "Usuário ou senha inválidos")
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id,nome,senha_hash FROM usuarios WHERE id=? COLLATE NOCASE AND ativo=1",
            (username,),
        ).fetchone()
        if not row or not senha_valida(password, row["senha_hash"]):
            _record_login_failure(client_ip)
            raise HTTPException(401, "Usuário ou senha inválidos")
        with _login_attempts_lock:
            _login_attempts.pop(client_ip, None)
        token = secrets.token_urlsafe(32)
        from datetime import datetime, timezone
        conn.execute(
            "INSERT INTO sessoes(token,usuario_id,criado_em) VALUES (?,?,?)",
            (token, row["id"], datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        response.set_cookie(
            "eb_sessao", token, httponly=True, samesite="lax", path="/", secure=False,
        )
        return {"usuario": {"id": row["id"], "nome": row["nome"]}}
    finally:
        conn.close()


def _cookie_user(token):
    if not token:
        return None
    conn = connect()
    try:
        row = conn.execute(
            """SELECT u.id,u.nome FROM sessoes s JOIN usuarios u ON u.id=s.usuario_id
               WHERE s.token=? AND u.ativo=1""",
            (token,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


@app.get("/api/me")
def api_me(request: Request):
    user = _cookie_user(request.cookies.get("eb_sessao"))
    if not user:
        raise HTTPException(401, "Faça login para continuar")
    return {"usuario": user}


@app.post("/api/logout")
def api_logout(request: Request, response: Response):
    token = request.cookies.get("eb_sessao")
    if token:
        conn = get_connection()
        try:
            conn.execute("DELETE FROM sessoes WHERE token=?", (token,))
            conn.commit()
        finally:
            conn.close()
    response.delete_cookie("eb_sessao", path="/", httponly=True, samesite="lax", secure=False)
    return {"ok": True}


@app.get("/api/usuarios")
def api_users():
    conn = get_connection()
    try:
        return {"usuarios": [
            {
                "id": row["id"], "nome": row["nome"],
                "pode_entrar": bool(row["ativo"] and row["senha_hash"]),
            }
            for row in conn.execute("SELECT id,nome,senha_hash,ativo FROM usuarios ORDER BY id")
        ]}
    finally:
        conn.close()


@app.get("/api/vocabulario")
def api_vocabulary():
    return vocabulario_publico()


@app.get("/api/painel")
def api_dashboard():
    conn = get_connection()
    try:
        rows = [dict(row) for row in conn.execute("SELECT * FROM casos")]
        recent = sorted(rows, key=lambda item: item["data_registro"], reverse=True)[:5]
        counts = {area: sum(1 for case in rows if case["area"] == area) for area in AREAS}
        return {
            "total_casos": len(rows),
            "em_analise": sum(1 for case in rows if case["situacao"] in ("Em triagem", "Em análise")),
            "em_andamento": sum(1 for case in rows if case["situacao"] == "Em andamento"),
            "concluidos": sum(1 for case in rows if case["situacao"] in ("Concluído", "Arquivado")),
            "recentes": [_case_summary(case, conn) for case in recent],
            "por_area": counts,
            "data_dos_dados": max(case["data_registro"] for case in rows) if rows else None,
        }
    finally:
        conn.close()


@app.get("/api/casos")
def api_cases(
    q: str = "", area: str | None = None, tipo: str | None = None,
    situacao: str | None = None, resultado: str | None = None,
    responsavel: str | None = None,
):
    conn = get_connection()
    try:
        rows = [dict(row) for row in conn.execute("SELECT * FROM casos ORDER BY data_registro DESC")]
        matching = []
        query = _normalize_search(q)
        for case in rows:
            if area and case["area"] != area:
                continue
            if tipo and case["tipo_demanda"] != tipo:
                continue
            if situacao and case["situacao"] != situacao:
                continue
            if responsavel == "sem_responsavel":
                if conn.execute(
                    "SELECT 1 FROM caso_responsaveis WHERE caso_id=? LIMIT 1", (case["id"],)
                ).fetchone():
                    continue
            elif responsavel and not conn.execute(
                "SELECT 1 FROM caso_responsaveis WHERE caso_id=? AND usuario_id=?",
                (case["id"], responsavel),
            ).fetchone():
                continue
            if resultado == "sem_resultado" and case["resultado"] is not None:
                continue
            if resultado and resultado != "sem_resultado" and case["resultado"] != resultado:
                continue
            if query:
                docs = conn.execute("SELECT nome FROM documentos WHERE caso_id=?", (case["id"],)).fetchall()
                facts = conn.execute("SELECT descricao FROM fatos WHERE caso_id=?", (case["id"],)).fetchall()
                contents = [
                    case["id"], case["resumo_fatos"], case["questao_juridica"], case["encaminhamento"] or "",
                    *(row["nome"] for row in docs), *(row["descricao"] for row in facts),
                ]
                if not any(query in _normalize_search(value) for value in contents):
                    continue
            matching.append(_case_summary(case, conn))
        return {"casos": matching, "total": len(matching)}
    finally:
        conn.close()


@app.get("/api/casos/{case_id}")
def api_case(case_id: str):
    conn = get_connection()
    try:
        result = _case_full(conn, case_id)
        if not result:
            raise HTTPException(404, "Caso não encontrado")
        return result
    finally:
        conn.close()


@app.post("/api/casos/{case_id}/simulacao")
def api_simulation(case_id: str, body: dict, request: Request):
    if "encerrar" in body and not isinstance(body["encerrar"], bool):
        raise HTTPException(422, "encerrar deve ser booleano")
    conn = connect_readonly()
    try:
        case = _case_full(conn, case_id)
    finally:
        conn.close()
    if not case:
        raise HTTPException(404, "Caso não encontrado")
    try:
        allow_ai = not ai_provider.ai_enabled() or ai_provider.consume_ai_quota(request.cookies.get("eb_sessao", ""))
        failure = None if allow_ai or not ai_provider.ai_enabled() else ai_provider.AI_QUOTA_MESSAGE
        return simulate_judge(case, body, allow_ai=allow_ai, quota_failure=failure)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/api/casos")
def api_create_case(body: dict):
    return _save_case(body)


@app.put("/api/casos/{case_id}")
def api_update_case(case_id: str, body: dict):
    return _save_case(body, case_id)


@app.put("/api/casos/{case_id}/responsaveis")
def api_set_case_responsaveis(case_id: str, body: dict):
    responsaveis = body.get("responsaveis")
    if not isinstance(responsaveis, list) or any(not isinstance(value, str) for value in responsaveis):
        raise HTTPException(422, "Responsável inválido")
    responsaveis = list(dict.fromkeys(responsaveis))
    conn = get_connection()
    try:
        if not conn.execute("SELECT 1 FROM casos WHERE id=?", (case_id,)).fetchone():
            raise HTTPException(404, "Caso não encontrado")
        if responsaveis:
            found = {
                row["id"] for row in conn.execute(
                    f"SELECT id FROM usuarios WHERE id IN ({','.join('?' for _ in responsaveis)})",
                    responsaveis,
                )
            }
            if found != set(responsaveis):
                raise HTTPException(422, "Responsável inválido")
        replace_case_responsaveis(conn, case_id, responsaveis)
        rebuild_case_responsible_relations(conn, case_id)
        conn.commit()
        return _case_full(conn, case_id)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@app.get("/api/orientacoes")
def api_orientations():
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM orientacoes ORDER BY area,tipo_demanda,id").fetchall()
        return [serialize_orientation(row) for row in rows]
    finally:
        conn.close()


@app.get("/api/orientacoes/{orientation_id}")
def api_orientation(orientation_id: str):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM orientacoes WHERE id=?", (orientation_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Orientação não encontrada")
        orientation = serialize_orientation(row)
        if orientation["area"] == "Geral":
            related_rows = conn.execute("SELECT id FROM casos ORDER BY data_registro DESC")
        else:
            related_rows = conn.execute(
                "SELECT id FROM casos WHERE area=? AND (? IS NULL OR tipo_demanda=?) ORDER BY data_registro DESC",
                (orientation["area"], orientation["tipo_demanda"], orientation["tipo_demanda"]),
            )
        orientation["casos_relacionados"] = [item["id"] for item in related_rows]
        return orientation
    finally:
        conn.close()


@app.post("/api/contexto")
def api_context(body: dict):
    demand = body.get("demanda")
    if not isinstance(demand, dict):
        raise HTTPException(422, "Informe a demanda")
    return recuperar_contexto(demand, body.get("excluir_caso_id"))


@app.post("/api/orientacao")
def api_orientation_suggestions(body: dict, request: Request):
    demand = body.get("demanda")
    if not isinstance(demand, dict):
        raise HTTPException(422, "Informe a demanda")
    context = recuperar_contexto(demand, body.get("excluir_caso_id"))
    deterministic = gerar_orientacao(demand, context)
    mode = "demonstracao"
    model = None
    failure = None
    suggestions = deterministic
    if ai_provider.ai_enabled():
        if not ai_provider.consume_ai_quota(request.cookies.get("eb_sessao", "")):
            failure = ai_provider.AI_QUOTA_MESSAGE
        else:
            try:
                generated = ai_provider.request_suggestions("orientacao", demand, context, deterministic)
                suggestions = ai_provider.validate_ai_result("orientacao", generated, context, deterministic)
                mode = "ia"
                model = ai_provider.model_id()
            except Exception as exc:
                failure = (str(exc).strip() or exc.__class__.__name__)[:200]
    response = {
        "modo": mode, "modelo": model, "contexto": context, **suggestions,
        "aviso": "Sugestões para revisão da equipe; não substituem análise de advogado(a).",
    }
    if failure:
        response["falha_ia"] = failure
    return response


@app.post("/api/revisar-minuta")
def api_review_minute(body: dict, request: Request):
    demand = body.get("demanda")
    minute = body.get("minuta")
    if not isinstance(demand, dict) or not isinstance(minute, str):
        raise HTTPException(422, "Informe a demanda e o texto da minuta")
    context = recuperar_contexto(demand, body.get("excluir_caso_id"))
    deterministic = revisar_minuta(demand, minute, context)
    mode = "demonstracao"
    model = None
    failure = None
    observations = deterministic
    if ai_provider.ai_enabled():
        if not ai_provider.consume_ai_quota(request.cookies.get("eb_sessao", "")):
            failure = ai_provider.AI_QUOTA_MESSAGE
        else:
            try:
                generated = ai_provider.request_suggestions("minuta", demand, context, deterministic, minute)
                observations = ai_provider.validate_ai_result("minuta", generated, context, deterministic)
                mode = "ia"
                model = ai_provider.model_id()
            except Exception as exc:
                failure = (str(exc).strip() or exc.__class__.__name__)[:200]
    response = {
        "modo": mode, "modelo": model, "contexto": context,
        "apontamentos": observations,
        "aviso": "Itens para revisão da equipe — não é instrução para protocolar a peça.",
    }
    if failure:
        response["falha_ia"] = failure
    return response


@app.get("/api/indicadores")
def api_indicators(area: str | None = None, tipo: str | None = None):
    return calcular_indicadores(area, tipo)


@app.get("/api/demo")
def api_demo():
    return {
        "demanda": deepcopy(DEMO_DEMANDA),
        "minuta": DEMO_MINUTA,
        "alteracoes": deepcopy(DEMO_ALTERACOES),
    }


@app.get("/")
def frontend_index():
    index = STATIC_DIR / "index.html"
    if not index.is_file():
        raise HTTPException(404, "Frontend ainda não instalado")
    return FileResponse(index)


app.mount("/static", StaticFiles(directory=str(STATIC_DIR), check_dir=False), name="static")
