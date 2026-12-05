import base64
import json
import traceback

from . import gestao, knowledge, pipeline


def _resp(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps(body, ensure_ascii=False, default=str)}


def route(method, path, body, query, usuario=None):
    path = "/" + path.strip("/")
    if path.startswith("/api"):
        path = path[4:] or "/"
    usuario = usuario or "u-lucas"
    if path == "/health":
        return 200, {"ok": True}
    if path == "/gestao/eu":
        return 200, {"usuario": gestao.usuario(usuario), "permissoes": sorted(gestao.permissoes_de(usuario)),
                     "usuarios": [{"id": u["id"], "nome": u["nome"], "perfil": u["perfil"]} for u in gestao.config()["usuarios"] if u.get("ativo", True)]}
    if path.startswith("/gestao"):
        if method == "GET":
            gestao.exigir(usuario, "visualizar")
            return 200, dict(gestao.config(), catalogo_permissoes=gestao.PERMISSOES)
        gestao.exigir(usuario, "gerir_usuarios")
        acoes = {"/gestao/usuarios": lambda: gestao.salvar_usuario(body),
                 "/gestao/usuarios/remover": lambda: gestao.remover_usuario(body["id"]),
                 "/gestao/perfis": lambda: gestao.salvar_perfil(body),
                 "/gestao/perfis/remover": lambda: gestao.remover_perfil(body["nome"]),
                 "/gestao/elegibilidade": lambda: gestao.salvar_elegibilidade(body)}
        if path not in acoes:
            return 404, {"erro": "rota não encontrada"}
        return 200, dict(acoes[path](), catalogo_permissoes=gestao.PERMISSOES)
    if method == "POST":
        perm = {"/triagem": "criar_triagem", "/orientacoes/publicar": "publicar_orientacao",
                "/orientacoes/resetar": "publicar_orientacao"}.get(path, "aprovar_revisao" if path.endswith("/aprovar") else "visualizar")
    else:
        perm = "visualizar"
    gestao.exigir(usuario, perm)
    if path == "/triagem" and method == "POST":
        return 200, pipeline.triagem(body, usuario)
    if path.startswith("/triagens/") and path.endswith("/aprovar") and method == "POST":
        t = pipeline.aprovar(path.split("/")[2], usuario, body.get("comentario", ""))
        return (200, t) if t else (404, {"erro": "não encontrada"})
    if path == "/triagens":
        return 200, pipeline.historico()
    if path.startswith("/triagens/"):
        t = pipeline.store.get(f"triagem#{path.split('/')[-1]}")
        return (200, t) if t else (404, {"erro": "não encontrada"})
    if path == "/fonte":
        f = pipeline.fonte(query.get("id", ""), query.get("triagem"))
        return (200, f) if f else (404, {"erro": "fonte não encontrada"})
    if path == "/orientacoes":
        return 200, knowledge.orientacoes()
    if path == "/orientacoes/publicar" and method == "POST":
        return 200, knowledge.publicar(body["id"], body["versao"], body.get("data"))
    if path == "/orientacoes/resetar" and method == "POST":
        return 200, knowledge.resetar()
    if path == "/casos":
        return 200, knowledge.CASOS
    return 404, {"erro": f"rota não encontrada: {method} {path}"}


def lambda_handler(event, context):
    http = event.get("requestContext", {}).get("http", {})
    method = http.get("method", "GET")
    if method == "OPTIONS":
        return _resp(200, {})
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    try:
        body = json.loads(raw) if raw else {}
        headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
        status, out = route(method, event.get("rawPath", "/"), body, event.get("queryStringParameters") or {}, headers.get("x-usuario"))
        return _resp(status, out)
    except PermissionError as e:
        return _resp(403, {"erro": str(e)})
    except ValueError as e:
        return _resp(400, {"erro": str(e)})
    except Exception as e:
        traceback.print_exc()
        return _resp(500, {"erro": str(e)})
