from collections import defaultdict

from app.db import get_connection
from app.seed_data import FONTE_SEED


RESULT_CATEGORIES = ["Favorável", "Parcialmente favorável", "Desfavorável", "Acordo"]
MINIMUM_SAMPLE = 5


def calcular_indicadores(area=None, tipo=None):
    conn = get_connection()
    try:
        clauses = []
        params = []
        if area:
            clauses.append("area=?")
            params.append(area)
        if tipo:
            clauses.append("tipo_demanda=?")
            params.append(tipo)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        cases = [dict(row) for row in conn.execute("SELECT * FROM casos" + where, params)]
        total = len(cases)
        excluded_open = sum(
            1 for case in cases
            if case["situacao"] not in ("Concluído", "Arquivado") or case["resultado"] is None
        )
        concluded = [
            case for case in cases
            if case["situacao"] in ("Concluído", "Arquivado") and case["resultado"] is not None
        ]
        indeterminate = sum(1 for case in concluded if case["resultado"] == "Indeterminado")
        denominator_cases = [case for case in concluded if case["resultado"] != "Indeterminado"]
        denominator = len(denominator_cases)
        counts = {category: sum(1 for case in denominator_cases if case["resultado"] == category)
                  for category in RESULT_CATEGORIES}
        sufficient = denominator >= MINIMUM_SAMPLE
        percentages = (
            {category: round(count * 100.0 / denominator, 1) for category, count in counts.items()}
            if sufficient else None
        )
        doc_frequency = defaultdict(lambda: {"nome": "", "casos_com_documento": 0, "casos_favoraveis": 0})
        if sufficient:
            ids = [case["id"] for case in denominator_cases]
            if ids:
                placeholders = ",".join("?" for _ in ids)
                rows = conn.execute(
                    f"""SELECT d.caso_id,d.chave,d.nome,d.status,c.resultado
                        FROM documentos d JOIN casos c ON c.id=d.caso_id
                        WHERE d.caso_id IN ({placeholders})""",
                    ids,
                ).fetchall()
                seen_presented = set()
                for row in rows:
                    if row["status"] != "apresentado":
                        continue
                    key = (row["caso_id"], row["chave"])
                    if key in seen_presented:
                        continue
                    seen_presented.add(key)
                    item = doc_frequency[row["chave"]]
                    item["nome"] = row["nome"]
                    item["casos_com_documento"] += 1
                    if row["resultado"] == "Favorável":
                        item["casos_favoraveis"] += 1
        max_date = conn.execute(
            "SELECT MAX(data_registro) FROM casos WHERE fonte=?", (FONTE_SEED,),
        ).fetchone()[0]
        return {
            "data_dos_dados": max_date,
            "filtros": {"area": area, "tipo": tipo},
            "total_filtrado": total,
            "excluidos": {
                "em_andamento_ou_sem_resultado": excluded_open,
                "indeterminado": indeterminate,
            },
            "denominador": denominator,
            "contagens": counts,
            "percentuais": percentages,
            "amostra_suficiente": sufficient,
            "minimo_amostra": MINIMUM_SAMPLE,
            "mensagem": None if sufficient else "Amostra insuficiente: os dados não permitem uma estimativa confiável",
            "frequencia_documentos_favoraveis": [
                {"chave": key, **item} for key, item in sorted(doc_frequency.items())
            ] if sufficient else [],
            "aviso_causalidade": "Frequência não indica causa e não representa probabilidade de resultado.",
            "aviso": "Demonstração com dados sintéticos — não representa estatísticas reais do DJ.",
        }
    finally:
        conn.close()
