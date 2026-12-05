from datetime import date

from . import knowledge, pipeline

CATEGORIAS = ["favoravel", "parcialmente_favoravel", "desfavoravel", "acordo"]
AMOSTRA_MINIMA = 5


def calcular(q):
    filtros = {k: q[k] for k in ("area", "tipo_demanda", "responsavel") if q.get(k)}
    base = [c for c in knowledge.casos()
            if (not filtros.get("area") or c["area"] == filtros["area"])
            and (not filtros.get("tipo_demanda") or c["tipo_demanda"] == filtros["tipo_demanda"])
            and (not filtros.get("responsavel") or filtros["responsavel"] in {r["usuario"] for r in c.get("responsaveis", [])})]
    incluidos = [c for c in base if c["situacao"] == "Concluído" and c.get("resultado") in CATEGORIAS]
    excl_andamento = [c for c in base if c["situacao"] != "Concluído"]
    excl_indet = [c for c in base if c["situacao"] == "Concluído" and c.get("resultado") not in CATEGORIAS]
    n = len(incluidos)
    suficiente = n >= AMOSTRA_MINIMA
    dist = []
    for cat in CATEGORIAS:
        k = sum(c["resultado"] == cat for c in incluidos)
        dist.append({"categoria": cat, "rotulo": pipeline.RESULTADO_ROTULO[cat], "quantidade": k,
                     "percentual": round(100 * k / n) if suficiente and n else None})
    fav = [c for c in incluidos if c["resultado"] in ("favoravel", "parcialmente_favoravel")]
    freq = {}
    for c in fav:
        for d in c.get("documentos_apresentados", []):
            freq[d] = freq.get(d, 0) + 1
    docs = sorted(({"documento": knowledge.DOCUMENTOS.get(d, d), "casos": k, "de": len(fav)} for d, k in freq.items()), key=lambda x: -x["casos"])[:8]
    datas = [(c.get("fonte") or {}).get("data_registro") or c.get("data") for c in base]
    return {
        "filtros": filtros, "amostra_minima": AMOSTRA_MINIMA, "n_incluidos": n, "suficiente": suficiente,
        "excluidos": {"em_andamento": len(excl_andamento), "indeterminado": len(excl_indet)}, "n_base": len(base),
        "distribuicao": dist, "documentos_em_favoraveis": docs if suficiente and fav else [],
        "data_dos_dados": max(d for d in datas if d) if any(datas) else None, "gerado_em": date.today().isoformat(),
        "casos_incluidos": [c["id"] for c in incluidos],
        "aviso": None if suficiente else f"Amostra comparável insuficiente ({n} caso(s) concluído(s) com resultado classificado; mínimo {AMOSTRA_MINIMA}). Os dados não permitem uma estimativa confiável, por isso não mostramos percentuais.",
    }
