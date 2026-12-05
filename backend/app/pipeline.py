import json
import math
import re
import time
import unicodedata
import uuid
from datetime import date

from . import bedrock, extracao_demo, gestao, ia, knowledge, store

CAMPOS_ROTULO = {
    "area": "Área", "polo_assistido": "Lado do assistido", "tipo_demanda": "Tipo de demanda",
    "citacao_judicial": "Citação judicial", "notificacao_extrajudicial": "Notificação extrajudicial", "contrato": "Contrato",
    "garantia": "Garantia", "purgou_mora_24m": "Purgação da mora nos últimos 24 meses", "acordo_informal": "Acordo informal de pagamento",
    "reconhece_divida": "Reconhece a dívida", "meses_atraso": "Meses em atraso",
}
PESOS = {"tipo_demanda": 3, "polo_assistido": 3, "citacao_judicial": 2, "contrato": 1, "garantia": 1,
         "notificacao_extrajudicial": 1, "purgou_mora_24m": 1, "acordo_informal": 1, "reconhece_divida": 2}
TIPOS = ["locacao_inadimplencia", "consumidor_negativacao", "consumidor_produto_defeito", "consumidor_bancario", "alimentos",
         "guarda", "verbas_rescisorias", "vinculo_empregaticio", "previdenciario", "outro"]
TIPO_ROTULO = {"locacao_inadimplencia": "Locação – inadimplência", "consumidor_negativacao": "Negativação indevida",
               "consumidor_produto_defeito": "Produto com defeito", "consumidor_bancario": "Tarifa bancária", "alimentos": "Alimentos",
               "guarda": "Guarda", "verbas_rescisorias": "Verbas rescisórias", "vinculo_empregaticio": "Vínculo empregatício",
               "previdenciario": "Previdenciário", "outro": "Outro"}
AREAS = ["Cível", "Consumidor", "Família", "Trabalhista", "Previdenciário", "Outros"]
POLO_ROTULO = {"locatario": "locatário", "locador": "locador", "alimentando": "alimentando", "trabalhador": "trabalhador",
               "autor": "autor", "reu": "réu", "indefinido": "indefinido"}
RESULTADO_ROTULO = {"favoravel": "Favorável", "parcialmente_favoravel": "Parcialmente favorável", "desfavoravel": "Desfavorável",
                    "acordo": "Acordo", "indeterminado": "Indeterminado", None: "Em andamento"}
STOP = set("para pela pelo como mais esta este isso essa esse aqui comigo minha meu porque quando depois ainda entao sobre entre desde tenho estou foram seria seus suas dele dela nao sim muito".split())

SCHEMA_EXTRACAO = {
    "type": "object",
    "properties": {
        "area": {"type": "string", "enum": AREAS},
        "tema": {"type": "string", "description": "Tema jurídico em até 5 palavras."},
        "tipo_demanda": {"type": "string", "enum": TIPOS},
        "polo_assistido": {"type": "string", "enum": list(POLO_ROTULO),
                           "description": "Quem é a pessoa atendida pelo DJ. Em locação use locatario/locador; alimentos=alimentando; trabalho=trabalhador; demais: autor (quem pede) ou reu. 'indefinido' se não for possível saber."},
        "citacao_judicial": {"type": ["boolean", "null"], "description": "true se já foi citado/recebeu oficial de justiça; false se o relato diz que ainda não há processo; null se não informado."},
        "notificacao_extrajudicial": {"type": ["boolean", "null"]},
        "contrato": {"type": ["string", "null"], "enum": ["escrito", "verbal", None]},
        "garantia": {"type": ["string", "null"], "enum": ["fiador", "caucao", "seguro", "nenhuma", None]},
        "meses_atraso": {"type": ["integer", "null"]},
        "purgou_mora_24m": {"type": ["boolean", "null"]},
        "acordo_informal": {"type": ["boolean", "null"]},
        "reconhece_divida": {"type": ["boolean", "null"], "description": "Em cobranças/negativação: o assistido reconhece a dívida?"},
        "parte_contraria_nome": {"type": ["string", "null"]},
        "documentos_mencionados": {"type": "array", "items": {"type": "string", "enum": list(knowledge.DOCUMENTOS)},
                                   "description": "Documentos que o relato diz que o assistido JÁ possui ou apresentou."},
        "trechos": {"type": "object", "additionalProperties": {"type": "string"},
                    "description": "Para cada campo preenchido, o trecho literal do relato que o sustenta."},
        "resumo": {"type": "string", "description": "Resumo neutro do relato em 1 frase."},
    },
    "required": ["area", "tema", "tipo_demanda", "polo_assistido", "documentos_mencionados", "trechos", "resumo"],
}
SYSTEM_EXTRACAO = ("Você estrutura relatos de triagem do Departamento Jurídico XI de Agosto. Extraia apenas o que está explícito. "
                   "Nunca suponha: sem informação, use null. Documentos: só os que o assistido já tem em mãos.")

SCHEMA_REDACAO = {
    "type": "object",
    "properties": {
        "recomendacao": {"type": "string", "description": "2 a 3 frases para o estagiário, sem parecer jurídico definitivo e sem prever resultado."},
        "justificativas": {"type": "array", "description": "No máximo 4 itens, 1 frase cada.", "items": {"type": "object", "properties": {
            "texto": {"type": "string"}, "fontes": {"type": "array", "items": {"type": "string"}}}, "required": ["texto", "fontes"]}},
        "comparacao_decisoes": {"type": "string", "description": "2 a 3 frases comparando os resultados e encaminhamentos dos casos semelhantes (diferenciando concluídos e em andamento). Não diga que um fator causou o resultado nem estime chance de êxito. Cite casos como [caso:ID]."},
        "por_que_mudou": {"type": ["string", "null"], "description": "Se houver 'mudancas', explique em 1 a 2 frases citando a fonte; senão null."},
    },
    "required": ["recomendacao", "justificativas", "comparacao_decisoes"],
}
SYSTEM_REDACAO = (
    "Você é o assistente de triagem do DJ XI de Agosto. Recebe um PACOTE DE CONTEXTO recuperado da camada de conhecimento. "
    "Use SOMENTE o pacote; toda justificativa cita IDs de 'fontes_permitidas'; não altere checklist, lacunas ou alertas; "
    "se houver alerta, recomende revisão humana; nunca preveja resultado nem diga quem vai ganhar; você apoia a equipe, não a substitui.")


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s).split()


def _termos(s):
    return {w for w in _norm(s) if len(w) >= 5 and w not in STOP}


def _matches(quando, campos):
    for k, v in (quando or {}).items():
        atual = campos.get(k)
        if isinstance(v, list):
            if atual not in v:
                return False
        elif atual != v:
            return False
    return True


def _cos(a, b):
    num = sum(x * y for x, y in zip(a, b))
    den = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return num / den if den else 0.0


def texto_caso(c):
    return f"{c['titulo']}. {c['resumo_fatos']} {c.get('questao_juridica') or ''}"


def extrair(relato, polo_informado=None, area_informada=None, tipo_informado=None):
    if ia.ativo():
        try:
            campos = bedrock.tool_call(bedrock.MODEL_EXTRACAO, SYSTEM_EXTRACAO, f"Relato:\n{relato}", "registrar_campos", SCHEMA_EXTRACAO)
            campos["_origem"] = "bedrock"
        except Exception as e:
            campos = dict(extracao_demo.extrair(relato), _origem="demo", erro_extracao=str(e)[:200])
    else:
        campos = dict(extracao_demo.extrair(relato), _origem="demo")
    if polo_informado:
        campos["polo_assistido"] = polo_informado
        campos.setdefault("trechos", {})["polo_assistido"] = "Informado no cadastro"
    if tipo_informado and tipo_informado != "outro":
        campos["tipo_demanda"] = tipo_informado
    if area_informada:
        campos["area"] = area_informada
    campos.setdefault("area", "Outros")
    return campos


def buscar_casos(relato, campos, k=4, excluir=None):
    q = None
    if ia.ativo():
        try:
            q = bedrock.embed([relato], "search_query")[0]
        except Exception:
            q = None
    termos_q = _termos(relato)
    docs_q = set(campos.get("documentos_mencionados") or [])
    resultados = []
    for caso in knowledge.casos():
        if caso["id"] == excluir:
            continue
        cc = dict(caso.get("campos") or {}, tipo_demanda=caso["tipo_demanda"], polo_assistido=caso["polo_assistido"])
        motivos, diverge, peso_ok, peso_tot = [], [], 0, 0
        if caso["area"] == campos.get("area"):
            motivos.append(f"Mesma área ({caso['area']})")
        for campo, peso in PESOS.items():
            a, b = campos.get(campo), cc.get(campo)
            if a is None or b is None:
                continue
            peso_tot += peso
            rot = CAMPOS_ROTULO[campo]
            if a == b:
                peso_ok += peso
                val = TIPO_ROTULO.get(a) if campo == "tipo_demanda" else POLO_ROTULO.get(a) if campo == "polo_assistido" else ("sim" if a is True else "não" if a is False else a)
                motivos.append(f"{rot}: {val}")
            else:
                diverge.append(rot)
        estrutural = peso_ok / peso_tot if peso_tot else 0
        comuns = sorted(termos_q & _termos(texto_caso(caso)))[:5]
        if comuns:
            motivos.append("Fatos com termos em comum: " + ", ".join(comuns))
        docs_comuns = docs_q & set(caso.get("documentos_apresentados") or [])
        if docs_comuns:
            motivos.append("Documentos em comum: " + ", ".join(knowledge.DOCUMENTOS[d] for d in sorted(docs_comuns)))
        emb = knowledge.embedding_caso(caso)
        if q and emb:
            texto = max(0.0, min(1.0, (_cos(q, emb) - 0.2) / 0.6))
        else:
            texto = min(1.0, len(comuns) / 4)
        score = round(min(0.98, 0.55 * estrutural + 0.45 * texto), 2)
        resps = [{"nome": gestao.nome_usuario(r["usuario"]), "papel": r["papel"]} for r in caso.get("responsaveis", [])]
        resultados.append({
            "id": caso["id"], "titulo": caso["titulo"], "area": caso["area"], "data": caso.get("data"),
            "tipo_demanda": caso["tipo_demanda"], "tipo_rotulo": TIPO_ROTULO.get(caso["tipo_demanda"], caso["tipo_demanda"]),
            "tags": [caso["area"], TIPO_ROTULO.get(caso["tipo_demanda"], caso["tipo_demanda"])],
            "similaridade": score, "motivos": motivos, "diverge": diverge,
            "resumo": caso["resumo_fatos"], "situacao": caso["situacao"], "concluido": caso["situacao"] == "Concluído",
            "resultado": caso.get("resultado"), "resultado_rotulo": RESULTADO_ROTULO.get(caso.get("resultado"), caso.get("resultado")),
            "encaminhamento": caso.get("encaminhamento"), "desfecho": caso.get("desfecho"),
            "documentos_solicitados_depois": [knowledge.DOCUMENTOS.get(d, d) for d in caso.get("documentos_solicitados_depois") or []],
            "orientacao_aplicada": caso.get("orientacao_aplicada"), "responsaveis": resps,
            "registro": caso.get("fonte"), "sintetico": caso.get("sintetico", True), "fonte": f"caso:{caso['id']}",
        })
    resultados.sort(key=lambda r: r["similaridade"], reverse=True)
    return resultados[:k]


def checar_conflito(campos):
    nome = set(_norm(campos.get("parte_contraria_nome")))
    if len(nome) < 2:
        return None
    for p in knowledge.PARTES:
        if set(_norm(p["nome"])) <= nome or nome <= set(_norm(p["nome"])):
            assistido_em = [c["caso"] for c in p["casos"] if c["papel"] == "assistido"]
            if assistido_em:
                return {"parte": p["nome"], "casos": assistido_em}
    return None


def montar_contexto(campos, na_data, relato=""):
    gatilhos, fontes = [], {"relato", "orientacao:OI-GERAL@v1"}
    ori = None
    if campos["polo_assistido"] == "indefinido":
        gatilhos.append({"id": "GERAL-2", "nivel": "revisao", "fonte": "orientacao:OI-GERAL@v1",
                         "mensagem": "Não foi possível identificar quem é o assistido no conflito (polo). Confirme antes de seguir."})
    else:
        ori = knowledge.orientacao_vigente(campos["area"], campos["tipo_demanda"], campos["polo_assistido"], na_data)
    if not ori:
        ori = knowledge.get_orientacao("OI-GERAL", "v1")
        gatilhos.append({"id": "SEM-ORIENTACAO", "nivel": "aviso", "fonte": "orientacao:OI-GERAL@v1",
                         "mensagem": f"Não há orientação interna específica para “{TIPO_ROTULO.get(campos.get('tipo_demanda'), campos.get('tema'))}”. Checklist com base nas regras gerais do DJ; confirme com o supervisor."})
    conflito = checar_conflito(campos)
    if conflito:
        fontes.update(f"caso:{c}" for c in conflito["casos"])
        gatilhos.insert(0, {"id": "GERAL-1", "nivel": "bloqueio", "fonte": "orientacao:OI-GERAL@v1", "casos": conflito["casos"],
                            "mensagem": f"Possível conflito de interesses: {conflito['parte']} já foi assistido(a) pelo DJ (caso #{', #'.join(conflito['casos'])}). Encaminhe à coordenação antes de orientar."})
    tem = set(campos.get("documentos_mencionados") or [])
    if campos.get("contrato") == "verbal" and "contrato_locacao" in tem:
        gatilhos.append({"id": "INCONSISTENCIA-1", "nivel": "revisao", "fonte": "relato",
                         "mensagem": "Informação contraditória: o relato fala em contrato verbal, mas um contrato de locação foi marcado como apresentado. Confirme com o assistido."})
    of = f"orientacao:{ori['id']}@{ori['versao']}"
    fontes.add(of)
    checklist, perguntas, passos = [], [], []
    docs = list(ori["documentos_obrigatorios"])
    for cond in ori.get("documentos_condicionais", []):
        if _matches(cond["quando"], campos) and cond["documento"] not in docs:
            docs.append(cond["documento"])
    for d in docs:
        checklist.append({"documento": d, "nome": knowledge.DOCUMENTOS[d], "status": "informado" if d in tem else "faltando", "fonte": of})
    for p in ori["perguntas_obrigatorias"]:
        if campos.get(p["campo"]) is None:
            perguntas.append({"campo": p["campo"], "pergunta": p["pergunta"], "fonte": of})
    for p in ori["proximos_passos"]:
        if _matches(p["quando"], campos):
            passos.append({"id": p["id"], "texto": p["texto"], "fonte": of})
    for g in ori["gatilhos_revisao"]:
        if _matches(g["quando"], campos):
            gatilhos.append({"id": g["id"], "nivel": g["nivel"], "mensagem": g["mensagem"], "fonte": of})
    if len(relato.strip()) < 90:
        gatilhos.append({"id": "INSUFICIENTE", "nivel": "aviso", "fonte": "relato",
                         "mensagem": "Relato muito curto: informações insuficientes para uma orientação confiável. Complete os fatos e recomende revisão humana."})
    return {"orientacao": {"id": ori["id"], "versao": ori["versao"], "titulo": ori["titulo"], "vigente_desde": ori["vigente_desde"], "fonte": of},
            "checklist": checklist, "perguntas": perguntas, "proximos_passos": passos, "gatilhos": gatilhos, "fontes": fontes}


def avaliar_amostra(casos, campos, gatilhos):
    pertinentes = [c for c in casos if c["tipo_demanda"] == campos.get("tipo_demanda") and c["similaridade"] >= 0.55]
    if len(pertinentes) < 2:
        gatilhos.append({"id": "POUCOS-CASOS", "nivel": "aviso", "fonte": "orientacao:OI-GERAL@v1",
                         "mensagem": f"Poucos casos anteriores pertinentes ({len(pertinentes)}). A base não sustenta comparação; recomenda-se revisão humana."})
    concl = [c for c in pertinentes if c["concluido"]]
    fav = [c["id"] for c in concl if c["resultado"] in ("favoravel",)]
    desf = [c["id"] for c in concl if c["resultado"] == "desfavoravel"]
    if fav and desf:
        gatilhos.append({"id": "CONFLITO-REGISTROS", "nivel": "aviso", "fonte": f"caso:{desf[0]}", "casos": fav[:2] + desf[:2],
                         "mensagem": f"Casos semelhantes tiveram resultados opostos (favorável: #{', #'.join(fav[:2])}; desfavorável: #{', #'.join(desf[:2])}). Compare as diferenças com o supervisor antes de definir a estratégia."})


def semaforo(ctx):
    niveis = {g["nivel"] for g in ctx["gatilhos"]}
    if niveis & {"bloqueio", "urgente", "revisao"}:
        return "vermelho"
    if any(c["status"] == "faltando" for c in ctx["checklist"]) or ctx["perguntas"] or "aviso" in niveis:
        return "amarelo"
    return "verde"


def contexto(body):
    """Recuperação de contexto (sem geração): campos, orientação vigente, checklist, alertas e casos semelhantes."""
    caso = knowledge.get_caso(body["caso_id"]) if body.get("caso_id") else None
    relato = (body.get("relato") or "").strip()
    if caso and not relato:
        docs = ", ".join(knowledge.DOCUMENTOS.get(d, d) for d in caso.get("documentos_apresentados", []))
        relato = f"{caso['resumo_fatos']} Questão jurídica: {caso.get('questao_juridica') or 'não informada'}." + (f" Documentos apresentados: {docs}." if docs else "")
    if not relato:
        raise ValueError("relato ou caso_id é obrigatório")
    adicional = (body.get("informacao_adicional") or "").strip()
    texto = relato + (f"\nInformação adicional: {adicional}" if adicional else "")
    na_data = body.get("data_triagem") or date.today().isoformat()
    campos = extrair(texto, body.get("polo") or (caso or {}).get("polo_assistido"), body.get("area") or (caso or {}).get("area"),
                     body.get("tipo_demanda") or (caso or {}).get("tipo_demanda"))
    if caso:
        campos["documentos_mencionados"] = sorted(set(campos.get("documentos_mencionados") or []) | set(caso.get("documentos_apresentados") or []))
    ctx = montar_contexto(campos, na_data, texto)
    casos = buscar_casos(texto, campos, excluir=caso["id"] if caso else None)
    avaliar_amostra(casos, campos, ctx["gatilhos"])
    for c in casos:
        ctx["fontes"].add(c["fonte"])
    for g in ctx["gatilhos"]:
        ctx["fontes"].add(g["fonte"])
    ctx["semaforo"] = semaforo(ctx)
    ctx["revisao_humana"] = ctx["semaforo"] == "vermelho" or any(g["id"] in ("POUCOS-CASOS", "CONFLITO-REGISTROS", "INSUFICIENTE") for g in ctx["gatilhos"])
    return {"relato": relato, "texto": texto, "informacao_adicional": adicional or None, "data_triagem": na_data, "campos": campos,
            "casos_semelhantes": casos, "caso_id": caso["id"] if caso else None, **ctx}


def comparar(anterior, atual):
    if not anterior:
        return None
    mud = []
    a_ori, b_ori = anterior.get("orientacao") or {}, atual.get("orientacao") or {}
    if (a_ori.get("id"), a_ori.get("versao")) != (b_ori.get("id"), b_ori.get("versao")):
        mud.append({"tipo": "orientacao", "antes": f"{a_ori.get('id')} {a_ori.get('versao')}", "agora": f"{b_ori.get('id')} {b_ori.get('versao')}", "fonte": b_ori.get("fonte")})
    a_docs = {c["documento"]: c for c in anterior.get("checklist", [])}
    for c in atual["checklist"]:
        prev = a_docs.pop(c["documento"], None)
        if not prev:
            mud.append({"tipo": "documento_novo", "agora": c["nome"], "fonte": c["fonte"]})
        elif prev["status"] != c["status"]:
            mud.append({"tipo": "documento_status", "agora": f"{c['nome']}: {c['status']}", "antes": prev["status"], "fonte": c["fonte"]})
    for c in a_docs.values():
        mud.append({"tipo": "documento_removido", "antes": c["nome"], "fonte": c["fonte"]})
    a_p = {p["texto"] for p in anterior.get("proximos_passos", [])}
    b_p = {p["texto"]: p for p in atual["proximos_passos"]}
    for t, p in b_p.items():
        if t not in a_p:
            mud.append({"tipo": "passo_novo", "agora": t, "fonte": p["fonte"]})
    for t in a_p - set(b_p):
        mud.append({"tipo": "passo_removido", "antes": t})
    a_g = {g["id"] for g in anterior.get("gatilhos", [])}
    for g in atual["gatilhos"]:
        if g["id"] not in a_g:
            mud.append({"tipo": "alerta_novo", "agora": g["mensagem"], "fonte": g["fonte"]})
    for g in anterior.get("gatilhos", []):
        if g["id"] not in {x["id"] for x in atual["gatilhos"]}:
            mud.append({"tipo": "alerta_removido", "antes": g["mensagem"]})
    if anterior.get("semaforo") != atual["semaforo"]:
        mud.append({"tipo": "semaforo", "antes": anterior.get("semaforo"), "agora": atual["semaforo"]})
    return mud


def redigir_demo(ctx, mudancas):
    faltando = [c["nome"] for c in ctx["checklist"] if c["status"] == "faltando"]
    of = ctx["orientacao"]["fonte"]
    alertas = [g for g in ctx["gatilhos"] if g["nivel"] in ("bloqueio", "urgente", "revisao")]
    rec = (f"{len(alertas)} alerta(s) exigem revisão humana antes de qualquer providência. " if alertas else "") + \
          (f"Solicite {len(faltando)} documento(s) pendente(s) e responda às perguntas listadas, conforme a orientação {ctx['orientacao']['id']} {ctx['orientacao']['versao']}." if faltando
           else "Os documentos exigidos pela orientação vigente foram informados; siga os próximos passos com o supervisor.")
    just = [{"texto": g["mensagem"], "fontes": [g["fonte"]]} for g in ctx["gatilhos"][:2]]
    just += [{"texto": f"Próximo passo previsto: {p['texto']}", "fontes": [p["fonte"]]} for p in ctx["proximos_passos"][:2]]
    concl = [c for c in ctx["casos_semelhantes"] if c["concluido"]]
    anda = [c for c in ctx["casos_semelhantes"] if not c["concluido"]]
    comp = "; ".join(f"[caso:{c['id']}] {c['resultado_rotulo'].lower()} ({c['encaminhamento']})" for c in concl) or "nenhum caso semelhante concluído"
    comp = f"Casos semelhantes concluídos: {comp}." + (f" Em andamento: {', '.join('[caso:' + c['id'] + ']' for c in anda)}." if anda else "") + \
           " Os resultados descrevem registros anteriores e não indicam a chance de êxito deste caso."
    pqm = None
    if mudancas:
        itens = [m.get("agora") or m.get("antes") for m in mudancas if m["tipo"] != "semaforo"][:3]
        pqm = "A nova informação ativou regras da orientação vigente: " + "; ".join(str(i) for i in itens) + "."
    return {"recomendacao": rec, "justificativas": just, "comparacao_decisoes": comp, "por_que_mudou": pqm, "_origem": "demo"}


def redigir(pacote, ctx, mudancas):
    if not ia.ativo():
        return redigir_demo(ctx, mudancas)
    permitidas = set(pacote["fontes_permitidas"])
    try:
        out = bedrock.tool_call(bedrock.MODEL_REDACAO, SYSTEM_REDACAO, "PACOTE DE CONTEXTO:\n" + json.dumps(pacote, ensure_ascii=False, indent=1),
                                "registrar_orientacao", SCHEMA_REDACAO, max_tokens=1200)
        for j in out.get("justificativas", []):
            j["fontes"] = [f for f in j.get("fontes", []) if f in permitidas]
        out["justificativas"] = [j for j in out.get("justificativas", []) if j["fontes"]]
        out["_origem"] = "bedrock"
        return out
    except Exception as e:
        return dict(redigir_demo(ctx, mudancas), erro=str(e)[:200])


def triagem(body, usuario=None):
    t0 = time.time()
    ctx = contexto(body)
    anterior = store.get(f"triagem#{body['anterior_id']}") if body.get("anterior_id") else None
    mudancas = comparar(anterior, ctx) if anterior else None
    pacote = {
        "relato": ctx["texto"], "campos_extraidos": {k: v for k, v in ctx["campos"].items() if not k.startswith("_") and k != "trechos"},
        "orientacao_vigente": ctx["orientacao"], "checklist": ctx["checklist"], "perguntas_pendentes": ctx["perguntas"],
        "proximos_passos": ctx["proximos_passos"], "alertas": ctx["gatilhos"], "semaforo": ctx["semaforo"],
        "casos_semelhantes": [{k: c[k] for k in ("fonte", "titulo", "situacao", "resultado_rotulo", "encaminhamento", "motivos", "diverge", "documentos_solicitados_depois")} for c in ctx["casos_semelhantes"]],
        "mudancas": mudancas, "fontes_permitidas": sorted(ctx["fontes"]),
    }
    redacao = redigir(pacote, ctx, mudancas)
    tid = uuid.uuid4().hex[:8]
    resultado = {
        "id": tid, "criado_em": time.strftime("%Y-%m-%dT%H:%M:%S"), "anterior_id": body.get("anterior_id"),
        **{k: ctx[k] for k in ("relato", "informacao_adicional", "data_triagem", "campos", "casos_semelhantes", "caso_id", "orientacao",
                               "checklist", "perguntas", "proximos_passos", "gatilhos", "semaforo", "revisao_humana")},
        "redacao": redacao, "mudancas": mudancas, "modo_ia": ia.rotulo(),
        "anterior": ({k: anterior[k] for k in ("id", "checklist", "proximos_passos", "gatilhos", "semaforo", "orientacao")} if anterior else None),
        "fontes": sorted(ctx["fontes"]), "duracao_s": round(time.time() - t0, 1), "criado_por": usuario, "aprovacao": None,
    }
    store.put(f"triagem#{tid}", resultado)
    if ctx["caso_id"]:
        caso = knowledge.get_caso(ctx["caso_id"])
        caso["ultima_triagem"] = tid
        knowledge.salvar_caso(caso)
    return resultado


def historico():
    out = []
    for t in store.list_prefix("triagem#"):
        status = {"vermelho": "Em revisão", "amarelo": "Aguardando documentos", "verde": "Triado"}[t["semaforo"]]
        if t.get("aprovacao"):
            status = "Aprovado pelo supervisor"
        out.append({"id": t["id"], "criado_em": t["criado_em"], "resumo": t["campos"].get("resumo"), "caso_id": t.get("caso_id"),
                    "titulo": (t["orientacao"] or {}).get("titulo"), "semaforo": t["semaforo"], "status": status, "anterior_id": t.get("anterior_id"),
                    "criado_por": gestao.nome_usuario(t.get("criado_por")) if t.get("criado_por") else None})
    return out


def aprovar(tid, usuario, comentario=""):
    t = store.get(f"triagem#{tid}")
    if not t:
        return None
    u = gestao.usuario(usuario) or {}
    t["aprovacao"] = {"por": u.get("nome"), "perfil": u.get("perfil"), "em": time.strftime("%Y-%m-%dT%H:%M:%S"), "comentario": comentario}
    store.put(f"triagem#{tid}", t)
    return t


def fonte(fid, triagem_id=None):
    if fid.startswith("caso:"):
        c = knowledge.get_caso(fid.split(":", 1)[1])
        if not c:
            return None
        f = c.get("fonte") or {}
        return {"tipo": "caso", "id": fid, "titulo": f"Caso #{c['id']} — {c['titulo']}", "data": c.get("data"), "conteudo": c["resumo_fatos"],
                "detalhes": {"Área / tipo": f"{c['area']} · {TIPO_ROTULO.get(c['tipo_demanda'], c['tipo_demanda'])}",
                             "Questão jurídica": c.get("questao_juridica") or "—", "Lado do assistido": POLO_ROTULO.get(c["polo_assistido"], c["polo_assistido"]),
                             "Situação": c["situacao"], "Resultado": RESULTADO_ROTULO.get(c.get("resultado"), c.get("resultado")),
                             "Encaminhamento": c.get("encaminhamento") or "—",
                             "Orientação aplicada": f"{c['orientacao_aplicada']['id']} {c['orientacao_aplicada']['versao']}" if c.get("orientacao_aplicada") else "—",
                             "Documentos apresentados": ", ".join(knowledge.DOCUMENTOS.get(d, d) for d in c.get("documentos_apresentados", [])) or "—",
                             "Documentos pendentes": ", ".join(knowledge.DOCUMENTOS.get(d, d) for d in c.get("documentos_pendentes", [])) or "—",
                             "Responsáveis": ", ".join(f"{gestao.nome_usuario(r['usuario'])} ({r['papel']})" for r in c.get("responsaveis", [])) or "—",
                             "Fonte do registro": f"{f.get('sistema')} · {f.get('registro')} · {f.get('data_registro')} · por {gestao.nome_usuario(f.get('registrado_por'))}"},
                "relacoes": knowledge.relacoes(c), "simulado": True, "caso_id": c["id"]}
    if fid.startswith("orientacao:"):
        oid, ver = fid.split(":", 1)[1].split("@")
        o = knowledge.get_orientacao(oid, ver)
        if not o:
            return None
        det = {"Status": o["status"], "Vigente desde": o.get("vigente_desde") or "—", "Revogada em": o.get("revogada_em") or "—",
               "Documentos obrigatórios": ", ".join(knowledge.DOCUMENTOS[d] for d in o["documentos_obrigatorios"]) or "—"}
        if o.get("requisitos"):
            det["Requisitos conferidos"] = "; ".join(f"{r['item']} ({r['base']})" for r in o["requisitos"])
        return {"tipo": "orientação", "id": fid, "titulo": f"{o['id']} {o['versao']} — {o['titulo']}", "data": o.get("vigente_desde"),
                "conteudo": o["trecho"], "detalhes": det, "simulado": True}
    if fid == "relato" and triagem_id:
        t = store.get(f"triagem#{triagem_id}")
        if t:
            return {"tipo": "relato", "id": fid, "titulo": "Relato da demanda (triagem atual)", "data": t["data_triagem"],
                    "conteudo": t["relato"] + (f"\n\nInformação adicional: {t['informacao_adicional']}" if t.get("informacao_adicional") else ""),
                    "detalhes": {CAMPOS_ROTULO.get(k, k): v for k, v in (t["campos"].get("trechos") or {}).items()}, "simulado": True}
    return None
