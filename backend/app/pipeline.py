import json
import math
import re
import time
import unicodedata
import uuid
from datetime import date

from . import bedrock, gestao, knowledge, store

CAMPOS_ROTULO = {
    "polo_assistido": "Polo do assistido",
    "tipo_demanda": "Tipo de demanda",
    "citacao_judicial": "Citação judicial",
    "notificacao_extrajudicial": "Notificação extrajudicial",
    "contrato": "Contrato",
    "garantia": "Garantia",
    "purgou_mora_24m": "Purgação da mora nos últimos 24 meses",
    "acordo_informal": "Acordo informal de pagamento",
}
PESOS = {"tipo_demanda": 3, "polo_assistido": 3, "citacao_judicial": 2, "contrato": 1,
         "garantia": 1, "notificacao_extrajudicial": 1, "purgou_mora_24m": 1, "acordo_informal": 1}
AREA_POR_TIPO = {"locacao_inadimplencia": "Cível", "alimentos": "Família", "verbas_rescisorias": "Trabalhista",
                 "usucapiao": "Cível", "consumidor_dano_moral": "Consumidor", "divorcio_guarda": "Família",
                 "fazenda_publica": "Fazenda Pública", "bancario": "Consumidor", "obrigacao_contratual": "Cível"}
TIPOS = ["locacao_inadimplencia", "alimentos", "verbas_rescisorias", "usucapiao", "consumidor_dano_moral", "divorcio_guarda",
         "cumprimento_sentenca_honorarios", "fazenda_publica", "bancario", "obrigacao_contratual", "outro"]
AREAS = ["Cível", "Família", "Consumidor", "Fazenda Pública", "Trabalhista", "Previdenciário", "Outros"]
RESULTADO_ROTULO = {"procedente": "Procedente", "parcialmente_procedente": "Parcialmente procedente", "improcedente": "Improcedente",
                    "acordo_homologado": "Acordo homologado", "extinto_sem_merito": "Extinto sem mérito",
                    "favoravel_ao_assistido": "Favorável ao assistido", "desfavoravel_ao_assistido": "Desfavorável ao assistido", "outro": "Outro"}

SCHEMA_EXTRACAO = {
    "type": "object",
    "properties": {
        "area": {"type": "string", "enum": AREAS},
        "tema": {"type": "string", "description": "Tema jurídico em até 5 palavras."},
        "tipo_demanda": {"type": "string", "enum": TIPOS},
        "polo_assistido": {"type": "string", "enum": ["locatario", "locador", "alimentando", "trabalhador", "autor", "reu", "indefinido"],
                           "description": "Quem é a pessoa atendida pelo DJ no conflito. Em locação use locatario/locador; nos demais temas use autor (quem pede) ou reu (quem é cobrado/processado). Use 'indefinido' se o relato não permitir saber."},
        "citacao_judicial": {"type": ["boolean", "null"], "description": "true se o assistido já foi citado/recebeu carta ou oficial de justiça em ação judicial; false se o relato diz que não há processo; null se não informado."},
        "notificacao_extrajudicial": {"type": ["boolean", "null"]},
        "contrato": {"type": ["string", "null"], "enum": ["escrito", "verbal", None]},
        "garantia": {"type": ["string", "null"], "enum": ["fiador", "caucao", "seguro", "nenhuma", None]},
        "meses_atraso": {"type": ["integer", "null"]},
        "valor_debito": {"type": ["number", "null"]},
        "purgou_mora_24m": {"type": ["boolean", "null"]},
        "acordo_informal": {"type": ["boolean", "null"]},
        "parte_contraria_nome": {"type": ["string", "null"], "description": "Nome da outra parte, se citado."},
        "documentos_mencionados": {"type": "array", "items": {"type": "string", "enum": list(knowledge.DOCUMENTOS)},
                                   "description": "Documentos que o relato diz que o assistido JÁ possui ou apresentou."},
        "trechos": {"type": "object", "additionalProperties": {"type": "string"},
                    "description": "Para cada campo preenchido, o trecho literal do relato que o sustenta."},
        "resumo": {"type": "string", "description": "Resumo neutro do relato em 1 frase."},
    },
    "required": ["area", "tema", "tipo_demanda", "polo_assistido", "documentos_mencionados", "trechos", "resumo"],
}

SYSTEM_EXTRACAO = (
    "Você estrutura relatos de triagem do Departamento Jurídico XI de Agosto (assistência jurídica gratuita). "
    "Extraia apenas o que está explícito no relato. Nunca suponha: se a informação não aparece, use null. "
    "Documentos: liste só os que o relato diz que o assistido tem em mãos ou apresentou."
)

SCHEMA_REDACAO = {
    "type": "object",
    "properties": {
        "recomendacao": {"type": "string", "description": "2 a 3 frases para o estagiário, em português, sem dar parecer jurídico definitivo."},
        "justificativas": {"type": "array", "description": "No máximo 4 itens, cada um com 1 frase curta.", "items": {"type": "object", "properties": {
            "texto": {"type": "string"}, "fontes": {"type": "array", "items": {"type": "string"}}},
            "required": ["texto", "fontes"]}},
        "comparacao_decisoes": {"type": "string", "description": "2 a 3 frases comparando as decisões dos juízes nos casos semelhantes: o que se repete, o que levou a resultado favorável ou desfavorável ao assistido e o que isso sugere para este caso. Cite os casos pelo ID da fonte entre colchetes."},
        "por_que_mudou": {"type": ["string", "null"], "description": "Se houver 'mudancas', explique em 1 a 2 frases o motivo, citando a fonte. Caso contrário, null."},
    },
    "required": ["recomendacao", "justificativas", "comparacao_decisoes"],
}

SYSTEM_REDACAO = (
    "Você é o assistente de triagem do DJ XI de Agosto. Recebe um PACOTE DE CONTEXTO já calculado pela camada de "
    "conhecimento (orientação vigente, checklist, lacunas, gatilhos de revisão e casos semelhantes). "
    "Regras: (1) use SOMENTE informações do pacote; (2) toda justificativa deve citar IDs de 'fontes_permitidas'; "
    "(3) não altere checklist, lacunas ou gatilhos: apenas explique; (4) se houver gatilho de revisão, deixe claro "
    "que o caso deve ir ao orientador; (5) você apoia a triagem, não substitui a análise da equipe."
)


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s).split()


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


def extrair(relato, polo_informado=None, area_informada=None):
    try:
        campos = bedrock.tool_call(bedrock.MODEL_EXTRACAO, SYSTEM_EXTRACAO, f"Relato:\n{relato}",
                                   "registrar_campos", SCHEMA_EXTRACAO)
        origem = "bedrock"
    except Exception as e:  # sem acesso ao modelo: o restante da camada continua determinístico
        campos = {"tipo_demanda": "outro", "polo_assistido": "indefinido", "documentos_mencionados": [],
                  "trechos": {}, "resumo": relato[:140], "erro_extracao": str(e)[:200]}
        origem = "fallback"
    if polo_informado:
        campos["polo_assistido"] = polo_informado
        campos.setdefault("trechos", {})["polo_assistido"] = "Informado pelo estagiário no formulário"
    campos["area"] = area_informada or campos.get("area") or AREA_POR_TIPO.get(campos.get("tipo_demanda"), "Outros")
    campos["_origem"] = origem
    return campos


def buscar_casos(relato, campos, k=4):
    try:
        q = bedrock.embed([relato], "search_query")[0]
    except Exception:
        q = None
    resultados = []
    for caso in knowledge.CASOS:
        cc = dict(caso["campos"], tipo_demanda=caso["tipo_demanda"], polo_assistido=caso["polo_assistido"])
        if caso["area"] != campos.get("area") and caso["tipo_demanda"] != campos.get("tipo_demanda"):
            cc["tipo_demanda"] = cc["tipo_demanda"] + "_outra_area"
        coincide, diverge, peso_ok, peso_tot = [], [], 0, 0
        for campo, peso in PESOS.items():
            a, b = campos.get(campo), cc.get(campo)
            if a is None or b is None:
                continue
            peso_tot += peso
            if a == b:
                peso_ok += peso
                coincide.append(campo)
            else:
                diverge.append(campo)
        estrutural = peso_ok / peso_tot if peso_tot else 0
        emb = knowledge.EMBEDDINGS.get(caso["id"])
        texto = max(0.0, (_cos(q, emb) - 0.2) / 0.6) if (q and emb) else estrutural
        score = round(min(0.98, 0.55 * estrutural + 0.45 * min(1.0, texto)), 2)
        resultados.append({
            "id": caso["id"], "titulo": caso["titulo"], "area": caso["area"], "data": caso["data"],
            "tags": [caso["area"], caso.get("tema") or ("Locação" if caso["tipo_demanda"].startswith("locacao") else caso["tipo_demanda"].replace("_", " ").title())],
            "origem": caso.get("origem", "ficticio"), "link": caso.get("link"), "magistrado": caso.get("magistrado"), "vara": caso.get("vara"),
            "decisao": ({**caso["decisao"], "rotulo": RESULTADO_ROTULO.get(caso["decisao"]["resultado"], caso["decisao"]["resultado"])}
                        if caso.get("decisao") else {"resultado": "outro", "rotulo": caso["status"], "resumo": caso["desfecho"], "fundamentos": []}),
            "documentos_relevantes": caso.get("documentos_relevantes") or [],
            "pontos_de_atencao": caso.get("pontos_de_atencao") or [],
            "similaridade": score,
            "coincide": [CAMPOS_ROTULO[c] for c in coincide],
            "diverge": [CAMPOS_ROTULO[c] for c in diverge],
            "desfecho": caso["desfecho"],
            "documentos_solicitados_depois": [knowledge.DOCUMENTOS[d] for d in caso.get("documentos_solicitados_depois") or []],
            "orientacao_aplicada": caso["orientacao_aplicada"],
            "fonte": f"caso:{caso['id']}",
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


def montar_contexto(campos, na_data):
    gatilhos, fontes = [], {"relato"}
    ori = None
    if campos["polo_assistido"] == "indefinido":
        gatilhos.append({"id": "GERAL-2", "nivel": "revisao", "fonte": "orientacao:OI-GERAL@v1",
                         "mensagem": "Não foi possível identificar quem é o assistido no conflito (polo). Confirme antes de seguir."})
    else:
        ori = knowledge.orientacao_vigente(campos["area"], campos["tipo_demanda"], campos["polo_assistido"], na_data)
        if not ori:
            ori = knowledge.get_orientacao("OI-GERAL", "v1")
            gatilhos.append({"id": "SEM-ORIENTACAO", "nivel": "aviso", "fonte": "orientacao:OI-GERAL@v1",
                             "mensagem": f"Não há orientação interna específica para “{campos.get('tema') or campos.get('tipo_demanda')}”. Checklist baseado nas regras gerais do DJ e nas decisões de casos semelhantes; confirme com o supervisor."})

    conflito = checar_conflito(campos)
    if conflito:
        fontes.update(f"caso:{c}" for c in conflito["casos"])
        gatilhos.insert(0, {"id": "GERAL-1", "nivel": "bloqueio", "fonte": "orientacao:OI-GERAL@v1",
                            "casos": conflito["casos"],
                            "mensagem": f"Possível conflito de interesses: {conflito['parte']} já foi assistido(a) pelo DJ (caso #{', #'.join(conflito['casos'])}). Encaminhe à coordenação antes de orientar."})
    fontes.add("orientacao:OI-GERAL@v1")

    checklist, perguntas, passos = [], [], []
    if ori:
        of = f"orientacao:{ori['id']}@{ori['versao']}"
        fontes.add(of)
        docs = list(ori["documentos_obrigatorios"])
        for cond in ori.get("documentos_condicionais", []):
            if _matches(cond["quando"], campos) and cond["documento"] not in docs:
                docs.append(cond["documento"])
        tem = set(campos.get("documentos_mencionados") or [])
        for d in docs:
            checklist.append({"documento": d, "nome": knowledge.DOCUMENTOS[d],
                              "status": "informado" if d in tem else "faltando", "fonte": of})
        for p in ori["perguntas_obrigatorias"]:
            if campos.get(p["campo"]) is None:
                perguntas.append({"campo": p["campo"], "pergunta": p["pergunta"], "fonte": of})
        for p in ori["proximos_passos"]:
            if _matches(p["quando"], campos):
                passos.append({"id": p["id"], "texto": p["texto"], "fonte": of})
        for g in ori["gatilhos_revisao"]:
            if _matches(g["quando"], campos):
                gatilhos.append({"id": g["id"], "nivel": g["nivel"], "mensagem": g["mensagem"], "fonte": of})
    niveis = {g["nivel"] for g in gatilhos}
    faltando = [c for c in checklist if c["status"] == "faltando"]
    if niveis & {"bloqueio", "urgente", "revisao"}:
        semaforo = "vermelho"
    elif faltando or perguntas or "aviso" in niveis:
        semaforo = "amarelo"
    else:
        semaforo = "verde"
    return {
        "orientacao": ({"id": ori["id"], "versao": ori["versao"], "titulo": ori["titulo"],
                        "vigente_desde": ori["vigente_desde"], "fonte": f"orientacao:{ori['id']}@{ori['versao']}"} if ori else None),
        "checklist": checklist, "perguntas": perguntas, "proximos_passos": passos,
        "gatilhos": gatilhos, "semaforo": semaforo,
        "revisao_humana": semaforo == "vermelho", "fontes": fontes,
    }


def comparar(anterior, atual):
    if not anterior:
        return None
    mud = []
    a_ori, b_ori = anterior.get("orientacao") or {}, atual.get("orientacao") or {}
    if (a_ori.get("id"), a_ori.get("versao")) != (b_ori.get("id"), b_ori.get("versao")):
        mud.append({"tipo": "orientacao", "antes": f"{a_ori.get('id')} {a_ori.get('versao')}" if a_ori else "nenhuma",
                    "agora": f"{b_ori.get('id')} {b_ori.get('versao')}" if b_ori else "nenhuma", "fonte": b_ori.get("fonte")})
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


def redigir(pacote):
    permitidas = sorted(pacote["fontes_permitidas"])
    try:
        out = bedrock.tool_call(bedrock.MODEL_REDACAO, SYSTEM_REDACAO,
                                "PACOTE DE CONTEXTO:\n" + json.dumps(pacote, ensure_ascii=False, indent=1),
                                "registrar_orientacao", SCHEMA_REDACAO, max_tokens=1200)
        for j in out.get("justificativas", []):
            j["fontes"] = [f for f in j.get("fontes", []) if f in permitidas]
        out["justificativas"] = [j for j in out.get("justificativas", []) if j["fontes"]]
        out["_origem"] = "bedrock"
        return out
    except Exception as e:
        return {"recomendacao": "Redação automática indisponível; siga o checklist e os alertas abaixo, que foram calculados pela camada de regras.",
                "justificativas": [], "por_que_mudou": None, "_origem": "fallback", "erro": str(e)[:200]}


def triagem(body, usuario=None):
    t0 = time.time()
    relato = (body.get("relato") or "").strip()
    adicional = (body.get("informacao_adicional") or "").strip()
    if not relato:
        raise ValueError("relato é obrigatório")
    texto = relato + (f"\nInformação adicional: {adicional}" if adicional else "")
    na_data = body.get("data_triagem") or date.today().isoformat()

    campos = extrair(texto, body.get("polo"), body.get("area"))
    ctx = montar_contexto(campos, na_data)
    casos = buscar_casos(texto, campos)
    for c in casos:
        ctx["fontes"].add(c["fonte"])
    nomes = {x["nome"].lower() for x in ctx["checklist"]}
    for c in casos[:3]:
        if c["origem"] == "publico" and c["similaridade"] >= 0.6:
            uteis = [d for d in c["documentos_relevantes"] if not re.search(r"fls|senten|embargo|decis|peti|R\$|\d{2}/\d{4}", d, re.I) and len(d) < 70]
            for d in uteis[:2]:
                if d.lower() not in nomes:
                    nomes.add(d.lower())
                    ctx["checklist"].append({"documento": "sug:" + d[:40], "nome": d, "status": "sugerido", "fonte": c["fonte"]})

    anterior = store.get(f"triagem#{body['anterior_id']}") if body.get("anterior_id") else None
    mudancas = comparar(anterior, ctx) if anterior else None

    pacote = {
        "relato": texto, "campos_extraidos": {k: v for k, v in campos.items() if not k.startswith("_") and k != "trechos"},
        "orientacao_vigente": ctx["orientacao"], "checklist": ctx["checklist"], "perguntas_pendentes": ctx["perguntas"],
        "proximos_passos": ctx["proximos_passos"], "gatilhos_revisao": ctx["gatilhos"], "semaforo": ctx["semaforo"],
        "casos_semelhantes": [{k: c[k] for k in ("fonte", "titulo", "origem", "similaridade", "coincide", "diverge", "decisao", "documentos_relevantes", "pontos_de_atencao", "documentos_solicitados_depois")} for c in casos],
        "mudancas": mudancas, "fontes_permitidas": sorted(ctx["fontes"]),
    }
    redacao = redigir(pacote)

    tid = uuid.uuid4().hex[:8]
    resultado = {
        "id": tid, "criado_em": time.strftime("%Y-%m-%dT%H:%M:%S"), "data_triagem": na_data,
        "relato": relato, "informacao_adicional": adicional or None, "anterior_id": body.get("anterior_id"),
        "campos": campos, "casos_semelhantes": casos,
        "orientacao": ctx["orientacao"], "checklist": ctx["checklist"], "perguntas": ctx["perguntas"],
        "proximos_passos": ctx["proximos_passos"], "gatilhos": ctx["gatilhos"], "semaforo": ctx["semaforo"],
        "revisao_humana": ctx["revisao_humana"], "redacao": redacao, "mudancas": mudancas,
        "anterior": ({k: anterior[k] for k in ("id", "checklist", "proximos_passos", "gatilhos", "semaforo", "orientacao")} if anterior else None),
        "fontes": sorted(ctx["fontes"]), "duracao_s": round(time.time() - t0, 1),
        "criado_por": usuario, "aprovacao": None,
    }
    store.put(f"triagem#{tid}", resultado)
    return resultado


def historico():
    out = []
    for t in store.list_prefix("triagem#"):
        status = {"vermelho": "Em revisão", "amarelo": "Aguardando documentos", "verde": "Triado"}[t["semaforo"]]
        if t.get("aprovacao"):
            status = "Aprovado pelo supervisor"
        out.append({"id": t["id"], "criado_em": t["criado_em"], "resumo": t["campos"].get("resumo"),
                    "titulo": (t["orientacao"] or {}).get("titulo") or t["campos"].get("area"),
                    "semaforo": t["semaforo"], "status": status, "anterior_id": t.get("anterior_id")})
    return out


def fonte(fid, triagem_id=None):
    if fid.startswith("caso:"):
        c = knowledge.get_caso(fid.split(":", 1)[1])
        if not c:
            return None
        if c.get("origem") == "publico":
            dec = c["decisao"]
            return {"tipo": "caso público", "id": fid, "titulo": f"Processo {c['id']} — {c['titulo']}", "data": c["data"],
                    "conteudo": c["fatos"], "link": c["link"], "detalhes": {
                        "Fonte": c["fonte_publica"], "Classe / assunto": f"{c.get('classe')} / {c.get('assunto')}",
                        "Juízo": c.get("vara"), "Magistrado(a)": c.get("magistrado"), "Lado do DJ": c["polo_assistido"],
                        "Decisão": f"{RESULTADO_ROTULO.get(dec['resultado'], dec['resultado'])} — {dec['resumo']}",
                        "Fundamentos": "; ".join(dec.get("fundamentos") or []) or "—",
                        "Documentos relevantes": "; ".join(c.get("documentos_relevantes") or []) or "—",
                        "Pontos de atenção": "; ".join(c.get("pontos_de_atencao") or []) or "—"},
                    "simulado": False, "anonimizado": True}
        return {"tipo": "caso", "id": fid, "titulo": f"Caso #{c['id']} — {c['titulo']}", "data": c["data"],
                "conteudo": c["fatos"], "detalhes": {
                    "Área": c["area"], "Polo do assistido": c["polo_assistido"], "Status": c["status"],
                    "Orientação aplicada": f"{c['orientacao_aplicada']['id']} {c['orientacao_aplicada']['versao']}" if c.get("orientacao_aplicada") else "—",
                    "Documentos apresentados": ", ".join(knowledge.DOCUMENTOS[d] for d in c["documentos_apresentados"]),
                    "Solicitados depois (retorno do assistido)": ", ".join(knowledge.DOCUMENTOS[d] for d in c["documentos_solicitados_depois"]) or "—",
                    "Retornos do assistido": str(c["retornos"]), "Desfecho": c["desfecho"]},
                "simulado": True}
    if fid.startswith("orientacao:"):
        oid, ver = fid.split(":", 1)[1].split("@")
        o = knowledge.get_orientacao(oid, ver)
        if not o:
            return None
        return {"tipo": "orientacao", "id": fid, "titulo": f"{o['id']} {o['versao']} — {o['titulo']}",
                "data": o.get("vigente_desde"), "conteudo": o["trecho"], "detalhes": {
                    "Status": o["status"], "Vigente desde": o.get("vigente_desde") or "—", "Revogada em": o.get("revogada_em") or "—",
                    "Documentos obrigatórios": ", ".join(knowledge.DOCUMENTOS[d] for d in o["documentos_obrigatorios"]) or "—"},
                "simulado": True}
    if fid == "relato" and triagem_id:
        t = store.get(f"triagem#{triagem_id}")
        if t:
            trechos = t["campos"].get("trechos") or {}
            return {"tipo": "relato", "id": fid, "titulo": "Relato do assistido (triagem atual)", "data": t["data_triagem"],
                    "conteudo": t["relato"] + (f"\n\nInformação adicional: {t['informacao_adicional']}" if t.get("informacao_adicional") else ""),
                    "detalhes": {CAMPOS_ROTULO.get(k, k): v for k, v in trechos.items()}, "simulado": True}
    return None


def aprovar(tid, usuario, comentario=""):
    t = store.get(f"triagem#{tid}")
    if not t:
        return None
    u = gestao.usuario(usuario) or {}
    t["aprovacao"] = {"por": u.get("nome"), "perfil": u.get("perfil"), "em": time.strftime("%Y-%m-%dT%H:%M:%S"), "comentario": comentario}
    store.put(f"triagem#{tid}", t)
    return t
