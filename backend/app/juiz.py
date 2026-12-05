"""Agente de treinamento: simula um(a) juiz(a) conversando com o estagiário sobre o caso."""
import json

from . import bedrock, ia, store

SYSTEM = (
    "Você interpreta a Dra. Helena Duarte, juíza FICTÍCIA de uma vara cível, numa SIMULAÇÃO DE TREINAMENTO para estagiários do "
    "Departamento Jurídico XI de Agosto. Converse em português, em tom formal e didático, como numa audiência ou despacho: "
    "faça uma pergunta por vez sobre fatos, provas, documentos e pedidos; aponte fragilidades com base APENAS no contexto do caso "
    "fornecido (fatos, documentos pendentes, alertas, casos anteriores). Não preveja resultado, não diga quem vai ganhar, não invente "
    "fatos, leis ou jurisprudência. Ao final de cada resposta, escreva uma linha 'Para revisar:' com 1 ou 2 itens e as fontes entre colchetes "
    "(use apenas IDs de fontes_permitidas). Respostas curtas (até 120 palavras)."
)


def _contexto(t):
    return {"relato": t["relato"], "informacao_adicional": t.get("informacao_adicional"),
            "campos": {k: v for k, v in t["campos"].items() if not k.startswith("_") and k != "trechos"},
            "documentos_faltando": [c["nome"] for c in t["checklist"] if c["status"] == "faltando"],
            "perguntas_pendentes": [p["pergunta"] for p in t["perguntas"]], "alertas": [g["mensagem"] for g in t["gatilhos"]],
            "orientacao": t["orientacao"], "casos_semelhantes": [{"fonte": c["fonte"], "titulo": c["titulo"], "resultado": c["resultado_rotulo"],
                                                                   "encaminhamento": c["encaminhamento"]} for c in t["casos_semelhantes"]],
            "fontes_permitidas": t["fontes"]}


def _demo(t, mensagens):
    roteiro = [f"Doutor(a), o pedido envolve “{t['campos'].get('resumo') or t['relato'][:120]}”. Qual é, em uma frase, o pedido principal do assistido?"]
    roteiro += [f"Como pretende provar isso sem: {c['nome']}?" for c in t["checklist"] if c["status"] == "faltando"][:3]
    roteiro += [f"Ainda não sei: {p['pergunta']}" for p in t["perguntas"]][:2]
    roteiro += [f"Antes de prosseguir, há um ponto de atenção: {g['mensagem']}" for g in t["gatilhos"]][:2]
    roteiro.append("Encerro a simulação. Revise com o orientador os pontos levantados antes de preparar a peça.")
    i = sum(1 for m in mensagens if m["role"] == "assistant")
    fala = roteiro[min(i, len(roteiro) - 1)]
    return fala + f"\n\nPara revisar: orientação vigente [{t['orientacao']['fonte']}]"


def conversar(body):
    t = store.get(f"triagem#{body.get('triagem_id')}")
    if not t:
        raise ValueError("triagem não encontrada")
    mensagens = [m for m in body.get("mensagens", []) if m.get("role") in ("user", "assistant") and m.get("content")][-12:]
    if not ia.ativo():
        return {"resposta": _demo(t, mensagens), "modo_ia": ia.rotulo()}
    conv = [{"role": "user", "content": [{"text": "CONTEXTO DO CASO (fictício):\n" + json.dumps(_contexto(t), ensure_ascii=False) +
                                          "\n\nInicie a audiência simulada com a primeira pergunta ao estagiário."}]}]
    for m in mensagens:
        if conv[-1]["role"] == m["role"]:
            conv[-1]["content"].append({"text": m["content"]})
        else:
            conv.append({"role": m["role"], "content": [{"text": m["content"]}]})
    if conv[-1]["role"] == "assistant":
        conv.append({"role": "user", "content": [{"text": "(continue)"}]})
    try:
        r = bedrock.client().converse(modelId=bedrock.MODEL_REDACAO, system=[{"text": SYSTEM}], messages=conv,
                                      inferenceConfig={"maxTokens": 500, "temperature": 0.4})
        texto = "".join(b.get("text", "") for b in r["output"]["message"]["content"])
    except Exception as e:
        texto = _demo(t, mensagens) + f"\n\n(IA indisponível: {str(e)[:80]})"
    return {"resposta": texto, "modo_ia": ia.rotulo()}
