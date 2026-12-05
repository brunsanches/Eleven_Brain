"""Transforma as sentenças públicas coletadas (raw_tjsp.json) em registros de caso anonimizados usando Claude (Bedrock).
Uso: python -m backend.scripts.estruturar_tjsp"""
import json
import os
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from backend.app import bedrock

RAW = os.path.join(os.path.dirname(__file__), "..", "raw_tjsp.json")
OUT = os.path.join(os.path.dirname(__file__), "..", "app", "data", "casos_publicos.json")

TIPOS = ["locacao_inadimplencia", "alimentos", "verbas_rescisorias", "usucapiao", "consumidor_dano_moral", "divorcio_guarda",
         "cumprimento_sentenca_honorarios", "fazenda_publica", "bancario", "obrigacao_contratual", "outro"]
SCHEMA = {
    "type": "object",
    "properties": {
        "area": {"type": "string", "enum": ["Cível", "Família", "Consumidor", "Fazenda Pública", "Trabalhista", "Previdenciário", "Outros"]},
        "tema": {"type": "string", "description": "Tema em até 5 palavras, ex.: 'Usucapião extraordinária'"},
        "tipo_demanda": {"type": "string", "enum": TIPOS},
        "polo_assistido": {"type": "string", "enum": ["autor", "reu", "indefinido"],
                           "description": "Lado representado pelo Departamento Jurídico XI de Agosto (exequente=autor, executado=réu)."},
        "titulo": {"type": "string", "description": "Título curto do caso, sem nomes de pessoas."},
        "fatos": {"type": "string", "description": "2 a 3 frases com os fatos, ANONIMIZADO: sem nomes de pessoas físicas, empresas pequenas, endereços ou CPF. Use 'o assistido', 'a parte ré' etc."},
        "pedido": {"type": "string"},
        "decisao_resultado": {"type": "string", "enum": ["procedente", "parcialmente_procedente", "improcedente", "acordo_homologado",
                                                         "extinto_sem_merito", "favoravel_ao_assistido", "desfavoravel_ao_assistido", "outro"]},
        "decisao_resumo": {"type": "string", "description": "1 a 2 frases: o que o juiz decidiu e se foi favorável ao assistido do DJ."},
        "fundamentos": {"type": "array", "items": {"type": "string"}, "description": "Até 3 fundamentos centrais da decisão (artigos de lei, provas)."},
        "documentos_relevantes": {"type": "array", "items": {"type": "string"}, "description": "Até 4 documentos/provas que pesaram ou faltaram na decisão."},
        "pontos_de_atencao": {"type": "array", "items": {"type": "string"}, "description": "Até 3 lições para a triagem de casos parecidos."},
    },
    "required": ["area", "tema", "tipo_demanda", "polo_assistido", "titulo", "fatos", "decisao_resultado", "decisao_resumo",
                 "fundamentos", "documentos_relevantes", "pontos_de_atencao"],
}
SYSTEM = ("Você estrutura sentenças públicas do TJSP em que o Departamento Jurídico XI de Agosto atuou, para uma base de "
          "conhecimento de triagem. Anonimize partes e advogados. Seja fiel ao texto: não invente fatos.")


def estruturar(r):
    try:
        meta = {k: r.get(k) for k in ("Classe", "Assunto", "Magistrado", "Comarca", "Foro", "Vara", "Data de Disponibilização")}
        out = bedrock.tool_call(bedrock.MODEL_EXTRACAO, SYSTEM, f"Metadados: {json.dumps(meta, ensure_ascii=False)}\n\nSentença:\n{r['texto'][:9000]}",
                                "registrar_caso", SCHEMA, max_tokens=1500)
    except Exception as e:
        print("erro", r["processo"], e)
        return None
    d = r.get("Data de Disponibilização") or ""
    data = "-".join(reversed(d.split("/"))) if d else None
    return {
        "id": r["processo"], "origem": "publico", "fonte_publica": "TJSP – Consulta de Julgados de 1º Grau",
        "link": "https://esaj.tjsp.jus.br/cjpg/pesquisar.do?" + urllib.parse.urlencode({"dadosConsulta.nuProcesso": r["processo"]}),
        "data": data, "area": out["area"], "tema": out["tema"], "tipo_demanda": out["tipo_demanda"], "polo_assistido": out["polo_assistido"],
        "titulo": out["titulo"], "fatos": out["fatos"], "pedido": out.get("pedido"),
        "classe": r.get("Classe"), "assunto": r.get("Assunto"), "magistrado": r.get("Magistrado"),
        "vara": ", ".join(x for x in [r.get("Vara"), r.get("Foro")] if x),
        "decisao": {"resultado": out["decisao_resultado"], "resumo": out["decisao_resumo"], "fundamentos": out["fundamentos"]},
        "documentos_relevantes": out["documentos_relevantes"], "pontos_de_atencao": out["pontos_de_atencao"],
        "campos": {}, "documentos_apresentados": [], "documentos_solicitados_depois": [], "status": "Sentença publicada",
        "desfecho": out["decisao_resumo"], "orientacao_aplicada": None, "retornos": None, "parte_contraria": None,
    }


if __name__ == "__main__":
    raw = json.load(open(RAW))
    with ThreadPoolExecutor(6) as ex:
        casos = [c for c in ex.map(estruturar, raw) if c]
    # anonimização: remove eventuais nomes em CAIXA ALTA remanescentes (padrão de partes nas sentenças)
    for c in casos:
        for k in ("fatos", "titulo", "decisao"):
            if k == "decisao":
                c[k]["resumo"] = re.sub(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{3,}(?: [A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}){1,}\b", "[parte]", c[k]["resumo"])
            else:
                c[k] = re.sub(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{3,}(?: [A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}){1,}\b", "[parte]", c[k])
    json.dump(casos, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(len(casos), "casos públicos estruturados")
