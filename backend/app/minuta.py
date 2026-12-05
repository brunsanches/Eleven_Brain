import json
import re
import unicodedata

from . import bedrock, ia, knowledge, store

SCHEMA = {"type": "object", "properties": {"apontamentos": {"type": "array", "description": "No máximo 4 itens adicionais.", "items": {
    "type": "object", "properties": {"categoria": {"type": "string", "enum": ["Inconsistência", "Lacuna", "Conferir"]},
                                     "descricao": {"type": "string"}, "trecho_minuta": {"type": ["string", "null"]},
                                     "fontes": {"type": "array", "items": {"type": "string"}}},
    "required": ["categoria", "descricao", "fontes"]}}}, "required": ["apontamentos"]}
SYSTEM = ("Você confere minutas FICTÍCIAS de petição inicial para a equipe do DJ XI de Agosto. Compare a minuta com o contexto do caso "
          "(fatos registrados, documentos, orientação). Aponte apenas inconsistências ou lacunas que o contexto sustenta, citando "
          "IDs de 'fontes_permitidas'. Não invente fatos, documentos nem fundamentos. Itens são para revisão da equipe, não instruções de protocolo.")


def _n(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def analisar(body):
    t = store.get(f"triagem#{body.get('triagem_id')}")
    if not t:
        raise ValueError("triagem não encontrada")
    texto = (body.get("texto") or "").strip()
    if len(texto) < 80:
        raise ValueError("cole uma minuta com pelo menos algumas linhas")
    pet = knowledge.get_orientacao("OI-PETICAO", "v1")
    fp = "orientacao:OI-PETICAO@v1"
    tn = _n(texto)
    aps = []
    for r in pet["requisitos"]:
        if not re.search(_n(r["regex"]), tn):
            aps.append({"categoria": "Requisito a conferir", "descricao": f"Não identificamos: {r['item']} ({r['base']}).", "fontes": [fp]})
    for c in t["checklist"]:
        if c["status"] == "faltando":
            aps.append({"categoria": "Documento pendente", "descricao": f"“{c['nome']}” ainda está pendente na triagem; confira se a minuta depende dele antes de enviar ao orientador.", "fontes": [c["fonte"]]})
    meses = t["campos"].get("meses_atraso")
    m = re.search(r"(\d+)\s*\(?[a-z]*\)?\s*mes", tn)
    if meses and m and int(m.group(1)) != meses:
        aps.append({"categoria": "Inconsistência", "descricao": f"A minuta fala em {m.group(1)} meses, mas o relato registrado indica {meses} meses em atraso.",
                    "trecho_minuta": m.group(0), "fontes": ["relato"]})
    polo = t["campos"].get("polo_assistido")
    if polo == "locatario" and re.search(r"despejo", tn) and re.search(r"requer.*(desocupa|despejo)|decret.*despejo", tn):
        aps.append({"categoria": "Inconsistência", "descricao": "A minuta pede despejo/desocupação, mas o assistido registrado é o locatário. Confira o polo e o tipo de peça.",
                    "fontes": [t["orientacao"]["fonte"], "relato"]})
    for g in t["gatilhos"]:
        if g["nivel"] in ("bloqueio", "urgente", "revisao"):
            aps.append({"categoria": "Revisão humana", "descricao": f"Alerta da triagem continua aberto: {g['mensagem']}", "fontes": [g["fonte"]]})
    origem = "regras"
    if ia.ativo():
        permitidas = set(t["fontes"])
        pacote = {"minuta": texto[:8000], "fatos_registrados": t["relato"], "campos": {k: v for k, v in t["campos"].items() if not k.startswith("_") and k != "trechos"},
                  "checklist": t["checklist"], "orientacao": t["orientacao"], "apontamentos_ja_feitos": [a["descricao"] for a in aps], "fontes_permitidas": sorted(permitidas)}
        try:
            extra = bedrock.tool_call(bedrock.MODEL_REDACAO, SYSTEM, json.dumps(pacote, ensure_ascii=False), "registrar_apontamentos", SCHEMA, max_tokens=900)
            for a in extra.get("apontamentos", []):
                a["fontes"] = [f for f in a.get("fontes", []) if f in permitidas]
                if a["fontes"]:
                    a["categoria"] = a.get("categoria") or "Conferir"
                    a["origem"] = "ia"
                    aps.append(a)
            origem = "regras + Amazon Bedrock"
        except Exception:
            pass
    out = {"apontamentos": aps, "origem": origem, "modo_ia": ia.rotulo(),
           "aviso": "Itens para revisão da equipe. Não são instruções para protocolar a peça; a decisão é do orientador."}
    t["minuta"] = {"texto": texto, **out}
    store.put(f"triagem#{t['id']}", t)
    return out
