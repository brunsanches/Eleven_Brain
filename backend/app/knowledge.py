import copy
import json
import os
from datetime import date

from . import store

DATA = os.path.join(os.path.dirname(__file__), "data")


def _load(name):
    with open(os.path.join(DATA, name)) as f:
        return json.load(f)


CASOS = [dict(c, origem="ficticio") for c in _load("casos.json")]
try:
    CASOS += _load("casos_publicos.json")
except FileNotFoundError:
    pass
ORIENTACOES_BASE = _load("orientacoes.json")
PARTES = _load("partes.json")
DOCUMENTOS = _load("documentos.json")
try:
    EMBEDDINGS = _load("embeddings.json")
except FileNotFoundError:
    EMBEDDINGS = {}

ESTADO_PK = "estado#orientacoes"


def orientacoes():
    """Orientações com o estado de publicação atual (versões publicadas durante a demo)."""
    estado = store.get(ESTADO_PK) or {}
    result = copy.deepcopy(ORIENTACOES_BASE)
    for o in result:
        key = f"{o['id']}@{o['versao']}"
        if key in estado:
            o.update(estado[key])
    return result


def publicar(oid, versao, data=None):
    data = data or date.today().isoformat()
    estado = store.get(ESTADO_PK) or {}
    for o in orientacoes():
        if o["id"] == oid and o["status"] == "publicada" and not o.get("revogada_em") and o["versao"] != versao:
            estado[f"{o['id']}@{o['versao']}"] = {"revogada_em": data}
    estado[f"{oid}@{versao}"] = {"status": "publicada", "vigente_desde": data}
    store.put(ESTADO_PK, estado)
    return orientacoes()


def resetar():
    store.delete(ESTADO_PK)
    return orientacoes()


def orientacao_vigente(area, tipo, polo, na_data):
    cands = [o for o in orientacoes()
             if o["tipo_demanda"] == tipo and (o["polo"] == polo or o["polo"] is None) and o["status"] == "publicada"
             and o["vigente_desde"] and o["vigente_desde"] <= na_data
             and (not o.get("revogada_em") or o["revogada_em"] > na_data)]
    cands.sort(key=lambda o: o["vigente_desde"], reverse=True)
    return cands[0] if cands else None


def get_orientacao(oid, versao):
    return next((o for o in orientacoes() if o["id"] == oid and o["versao"] == versao), None)


def get_caso(cid):
    return next((c for c in CASOS if c["id"] == cid), None)
