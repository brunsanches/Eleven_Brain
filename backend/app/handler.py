import base64
import json
import traceback

from . import knowledge, pipeline


def _resp(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps(body, ensure_ascii=False, default=str)}


def route(method, path, body, query):
    path = "/" + path.strip("/")
    if path.startswith("/api"):
        path = path[4:] or "/"
    if path == "/health":
        return 200, {"ok": True}
    if path == "/triagem" and method == "POST":
        return 200, pipeline.triagem(body)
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
        status, out = route(method, event.get("rawPath", "/"), body, event.get("queryStringParameters") or {})
        return _resp(status, out)
    except ValueError as e:
        return _resp(400, {"erro": str(e)})
    except Exception as e:
        traceback.print_exc()
        return _resp(500, {"erro": str(e)})
