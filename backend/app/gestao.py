import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
import uuid

from . import store

PERMISSOES = {
    "visualizar": "Visualizar casos, triagens e orientações",
    "criar_triagem": "Cadastrar casos e criar triagens",
    "aprovar_revisao": "Aprovar triagens que exigem revisão humana",
    "publicar_orientacao": "Publicar ou revogar orientações internas",
    "gerir_usuarios": "Gerir colaboradores, perfis e permissões",
}
PERFIS_PADRAO = {
    "Administrador": list(PERMISSOES),
    "Supervisor (juiz/orientador)": ["visualizar", "criar_triagem", "aprovar_revisao", "publicar_orientacao"],
    "Analista de processos": ["visualizar", "criar_triagem", "publicar_orientacao"],
    "Estagiário": ["visualizar", "criar_triagem"],
    "Visualizador": ["visualizar"],
}
SENHA_DEMO = "DJXI"
USUARIOS_PADRAO = [
    ("u-est1", "ESTAGIARIO1", "Lucas Bezerra", "Estagiário", "4º ano · Cível (locação)"),
    ("u-est2", "ESTAGIARIO2", "Marina Costa", "Estagiário", "3º ano · Família"),
    ("u-est3", "ESTAGIARIO3", "Rafael Souza", "Estagiário", "5º ano · Consumidor e Trabalho"),
    ("u-sup1", "SUPERVISOR1", "Dra. Ana Prado", "Supervisor (juiz/orientador)", "Orientadora · Cível"),
    ("u-admin", "ADMIN", "Coordenação DJ", "Administrador", "Coordenação"),
]
PK = "gestao#config#v2"
SECRET = os.environ.get("AUTH_SECRET", "dev-secret-local").encode()
TOKEN_TTL = 12 * 3600


def _hash(senha, salt):
    return hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt), 100_000).hex()


def _novo_usuario(uid, login, nome, perfil, classificacao, senha, email=""):
    salt = secrets.token_hex(16)
    return {"id": uid, "login": login.upper(), "nome": nome, "email": email, "perfil": perfil, "classificacao": classificacao,
            "ativo": True, "salt": salt, "senha_hash": _hash(senha, salt)}


def config():
    c = store.get(PK)
    if not c:
        c = {"perfis": PERFIS_PADRAO, "elegibilidade": {"renda_familiar_max_sm": 3},
             "usuarios": [_novo_usuario(*u, SENHA_DEMO) for u in USUARIOS_PADRAO]}
        store.put(PK, c)
    return c


def publico(c):
    return dict(c, usuarios=[{k: v for k, v in u.items() if k not in ("salt", "senha_hash")} for u in c["usuarios"]],
                catalogo_permissoes=PERMISSOES)


def salvar(c):
    store.put(PK, c)
    return publico(c)


def usuario(uid):
    return next((u for u in config()["usuarios"] if u["id"] == uid and u.get("ativo", True)), None)


def nome_usuario(uid):
    u = next((u for u in config()["usuarios"] if u["id"] == uid), None)
    return u["nome"] if u else uid


def permissoes_de(uid):
    u = usuario(uid)
    return set(config()["perfis"].get(u["perfil"], [])) if u else set()


def exigir(uid, perm):
    if perm not in permissoes_de(uid):
        u = usuario(uid)
        raise PermissionError(f"{u['nome'] if u else 'Usuário'} não tem a permissão “{PERMISSOES[perm]}”.")


def login(login_, senha):
    u = next((u for u in config()["usuarios"] if u["login"] == (login_ or "").strip().upper() and u.get("ativo", True)), None)
    if not u or not hmac.compare_digest(u["senha_hash"], _hash(senha or "", u["salt"])):
        raise PermissionError("Usuário ou senha inválidos.")
    payload = base64.urlsafe_b64encode(json.dumps({"uid": u["id"], "exp": int(time.time()) + TOKEN_TTL}).encode()).decode()
    sig = hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()
    return {"token": f"{payload}.{sig}", "usuario": {k: u[k] for k in ("id", "login", "nome", "perfil", "classificacao")}}


def validar_token(token):
    try:
        payload, sig = (token or "").split(".")
        if not hmac.compare_digest(sig, hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()):
            return None
        d = json.loads(base64.urlsafe_b64decode(payload))
        return d["uid"] if d["exp"] > time.time() and usuario(d["uid"]) else None
    except Exception:
        return None


def salvar_usuario(body):
    c = config()
    if not body.get("nome") or not re.match(r"^[A-Za-z0-9_.-]{3,}$", body.get("login", "")):
        raise ValueError("nome e login (mín. 3 caracteres, sem espaços) são obrigatórios")
    if body.get("perfil") not in c["perfis"]:
        raise ValueError("perfil inexistente")
    uid = body.get("id")
    atual = next((u for u in c["usuarios"] if u["id"] == uid), None) if uid else None
    if any(u["login"] == body["login"].upper() and u["id"] != uid for u in c["usuarios"]):
        raise ValueError("login já existe")
    if atual:
        atual.update({k: body[k] for k in ("nome", "email", "perfil", "classificacao", "ativo") if k in body})
        atual["login"] = body["login"].upper()
        if body.get("senha"):
            atual["salt"] = secrets.token_hex(16)
            atual["senha_hash"] = _hash(body["senha"], atual["salt"])
    else:
        if not body.get("senha"):
            raise ValueError("senha inicial é obrigatória")
        c["usuarios"].append(_novo_usuario("u-" + uuid.uuid4().hex[:6], body["login"], body["nome"], body["perfil"],
                                           body.get("classificacao", ""), body["senha"], body.get("email", "")))
    return salvar(c)


def remover_usuario(uid):
    c = config()
    c["usuarios"] = [u for u in c["usuarios"] if u["id"] != uid]
    return salvar(c)


def salvar_perfil(body):
    c = config()
    nome = (body.get("nome") or "").strip()
    perms = [p for p in body.get("permissoes", []) if p in PERMISSOES]
    if not nome:
        raise ValueError("nome do perfil é obrigatório")
    if nome == "Administrador" and "gerir_usuarios" not in perms:
        raise ValueError("o perfil Administrador precisa manter a permissão de gerir usuários")
    c["perfis"][nome] = perms
    return salvar(c)


def remover_perfil(nome):
    c = config()
    if any(u["perfil"] == nome for u in c["usuarios"]):
        raise ValueError("há colaboradores com este perfil")
    if nome == "Administrador":
        raise ValueError("o perfil Administrador não pode ser removido")
    c["perfis"].pop(nome, None)
    return salvar(c)


def salvar_elegibilidade(body):
    c = config()
    c["elegibilidade"] = {"renda_familiar_max_sm": float(body.get("renda_familiar_max_sm") or 3)}
    return salvar(c)
