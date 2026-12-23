"""Curated meanings and independent reference queries for the local benchmarks."""

from __future__ import annotations


def _entry(meaning, *terms):
    return {"meaning": meaning, "terms": terms}


GLOSSARY = {
    "adult-census": {
        "adult": _entry(
            "uma linha por pessoa da amostra",
            "censo",
            "pessoas",
            "amostra",
            "registros",
        ),
        "adult.age": _entry(
            "idade em anos", "idade", "anos", "mais velhas", "mais velhos"
        ),
        "adult.education": _entry(
            "nível de escolaridade", "escolaridade", "formação", "educacional"
        ),
        "adult.workclass": _entry(
            "modalidade de vínculo profissional",
            "tipo de trabalho",
            "vínculo",
            "modalidades de trabalho",
        ),
        "adult.class": _entry(
            "faixa de renda anual, alta renda significa >50K", "renda", "50K"
        ),
        "adult.hours-per-week": _entry("horas de trabalho por semana", "horas"),
        "adult.sex": _entry(
            "sexo declarado, Male corresponde a homens", "homens", "masculina"
        ),
    },
    "tpch-sf001": {
        "partsupp": {
            **_entry(
                "uma oferta por par peça e fornecedor",
                "fornecimento",
                "suprimento",
                "ofertas",
            ),
            "clarify": dict.fromkeys(
                ("investido", "comprometido"),
                "Somar os custos unitários ou multiplicar cada custo pela quantidade disponível?",
            ),
        },
        "supplier": {
            "meaning": "um fornecedor",
            "display": "s_name",
            "terms": ("fornecedores",),
        },
        "partsupp.ps_supplycost": _entry(
            "custo unitário da oferta, sem multiplicar pelo estoque",
            "custo",
            "preço",
            "valor unitário",
            "caro",
        ),
        "partsupp.ps_suppkey": _entry(
            "identificador do fornecedor da oferta",
            "fornecedores ativos",
            "parceiros fornecedores",
        ),
        "part.p_name": _entry("nome da peça", "peça", "produto", "sku", "nome do part"),
        "supplier.s_name": _entry(
            "nome do fornecedor", "fornecedor", "nome do supplier"
        ),
        "orders": _entry("uma linha por pedido", "pedidos"),
        "orders.o_totalprice": _entry("total cobrado pelo pedido", "valor dos pedidos"),
        "customer": _entry("uma linha por cliente", "clientes"),
        "customer.c_mktsegment": _entry(
            "segmento comercial do cliente",
            "segmento de mercado",
            "segmentos de mercado",
        ),
        "region.r_name": _entry("nome da região", "região", "regiões"),
        "nation.n_name": _entry("nome do país", "país", "países"),
    },
}

REFERENCES = {
    "adult-census": {
        "q_count": "SELECT COUNT(*) FROM adult",
        "q_avg_age": "SELECT AVG(age) FROM adult",
        "q_max_age": "SELECT MAX(age) FROM adult",
        "q_distinct_workclass": "SELECT COUNT(DISTINCT workclass) FROM adult",
        "q_top_education": """
            SELECT education FROM adult GROUP BY education
            HAVING COUNT(*) = (SELECT COUNT(*) FROM adult GROUP BY education
                               ORDER BY COUNT(*) DESC LIMIT 1)""",
        "q_count_high_class": "SELECT COUNT(*) FROM adult WHERE class = '>50K'",
        "q_avg_hours_male": """SELECT AVG("hours-per-week") FROM adult WHERE sex = 'Male'""",
    },
    "tpch-sf001": {
        "q_count": "SELECT COUNT(*) FROM partsupp",
        "q_top_product": """
            SELECT p_name FROM partsupp JOIN part ON ps_partkey = p_partkey
            GROUP BY ps_partkey HAVING COUNT(*) = (
              SELECT COUNT(*) FROM partsupp GROUP BY ps_partkey ORDER BY COUNT(*) DESC LIMIT 1)""",
        "q_distinct": "SELECT COUNT(DISTINCT ps_suppkey) FROM partsupp",
        "q_sum": "SELECT SUM(ps_supplycost) FROM partsupp",
        "q_lookup": """
            SELECT s_name FROM partsupp JOIN supplier ON ps_suppkey = s_suppkey
            WHERE ps_supplycost = (SELECT MAX(ps_supplycost) FROM partsupp)""",
        "q_lookup_value": "SELECT MAX(ps_supplycost) FROM partsupp",
        "q_avg": "SELECT AVG(ps_supplycost) FROM partsupp",
    },
}
ONE_OF = {"q_top_product", "q_lookup", "q_top_education"}


def sample_request(dataset, size, seed):
    from shaper import ShapeRequest

    if dataset == "tpch-sf001":
        return ShapeRequest(
            dataset=dataset,
            schema=["partsupp", "part", "supplier"],
            fact_table="partsupp",
            fk_preserving=True,
            volume=size,
            seed=seed,
        )
    if dataset == "adult-census":
        return ShapeRequest(
            dataset=dataset,
            schema=["adult"],
            volume=size,
            seed=seed,
            stratify_by="class",
        )
    raise ValueError(dataset)
