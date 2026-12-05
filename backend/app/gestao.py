import re
import uuid

from . import store

PERMISSOES = {
    "visualizar": "Visualizar triagens, casos e orientações",
    "criar_triagem": "Criar e atualizar triagens (cadastrar processo)",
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

USUARIOS_PADRAO = [
    {"id": "u-lucas", "nome": "Lucas Bezerra", "email": "lucas@exemplo.org", "perfil": "Estagiário", "ativo": True},
    {"id": "u-ana", "nome": "Dra. Ana Prado", "email": "ana@exemplo.org", "perfil": "Supervisor (juiz/orientador)", "ativo": True},
    {"id": "u-marcos", "nome": "Marcos Teixeira", "email": "marcos@exemplo.org", "perfil": "Analista de processos", "ativo": True},
    {"id": "u-admin", "nome": "Coordenação DJ", "email": "coordenacao@exemplo.org", "perfil": "Administrador", "ativo": True},
]

PK = "gestao#config"


def config():
    c = store.get(PK)
    if not c:
        c = {"perfis": PERFIS_PADRAO, "usuarios": USUARIOS_PADRAO, "elegibilidade": {"renda_familiar_max_sm": 3}}
        store.put(PK, c)
    return c


def salvar(c):
    store.put(PK, c)
    return c


def usuario(uid):
    return next((u for u in config()["usuarios"] if u["id"] == uid and u.get("ativo", True)), None)


def permissoes_de(uid):
    u = usuario(uid)
    if not u:
        return set()
    return set(config()["perfis"].get(u["perfil"], []))


def exigir(uid, perm):
    if perm not in permissoes_de(uid):
        u = usuario(uid)
        raise PermissionError(f"{u['nome'] if u else 'Usuário'} não tem a permissão “{PERMISSOES[perm]}”.")


def salvar_usuario(body):
    c = config()
    if not body.get("nome") or not re.match(r"[^@\s]+@[^@\s]+", body.get("email", "")):
        raise ValueError("nome e e-mail válidos são obrigatórios")
    if body.get("perfil") not in c["perfis"]:
        raise ValueError("perfil inexistente")
    uid = body.get("id") or "u-" + uuid.uuid4().hex[:6]
    novo = {"id": uid, "nome": body["nome"], "email": body["email"], "perfil": body["perfil"], "ativo": body.get("ativo", True)}
    c["usuarios"] = [u for u in c["usuarios"] if u["id"] != uid] + [novo]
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
