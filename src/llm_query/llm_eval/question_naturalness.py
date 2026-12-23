"""Four phrasings for each benchmark intent.

N0 gives schema names, N1 domain terms, N2 business intent and N3 implicit
context. An ambiguous phrasing may require a clarification before generation.
"""

from __future__ import annotations
from dataclasses import dataclass
from enum import Enum

class NaturalnessLevel(str, Enum):
    N0 = "N0"
    N1 = "N1"
    N2 = "N2"
    N3 = "N3"


ALL_LEVELS: tuple[NaturalnessLevel, ...] = (
    NaturalnessLevel.N0,
    NaturalnessLevel.N1,
    NaturalnessLevel.N2,
    NaturalnessLevel.N3,
)


@dataclass(frozen=True)
class Question:
    """One intent with its phrasings and caveats about ambiguity."""

    name: str
    key: str
    type: str
    wordings: dict[NaturalnessLevel, str]
    ambiguity_note: str | None = None

    def text(self, level: NaturalnessLevel | str) -> str:
        if isinstance(level, str):
            level = NaturalnessLevel(level)
        return self.wordings[level]


# ---------------------------------------------------------------------------
# Adult Census — 7 questions × 4 levels = 28 wordings
#
# ---------------------------------------------------------------------------

ADULT_QUESTIONS: tuple[Question, ...] = (
    Question(
        name="q_count",
        key="count",
        type="count",
        wordings={
            NaturalnessLevel.N0: "Quantas linhas existem na tabela adult?",
            NaturalnessLevel.N1: "Quantas pessoas estao registradas no censo?",
            NaturalnessLevel.N2: "Quantos registros temos no total?",
            NaturalnessLevel.N3: "Qual o tamanho da amostra que estamos analisando?",
        },
    ),
    Question(
        name="q_avg_age",
        key="avg_age",
        type="numeric",
        wordings={
            NaturalnessLevel.N0: "Qual e a media da coluna age na tabela adult?",
            NaturalnessLevel.N1: "Qual e a idade media das pessoas no censo?",
            NaturalnessLevel.N2: "Em media, quantos anos as pessoas tem?",
            NaturalnessLevel.N3: "Qual a idade media dessa populacao de adultos trabalhadores?",
        },
        ambiguity_note=(
            "N3 ainda mapeia para mean(age); 'idade tipica' poderia ser "
            "interpretada como mediana ou moda — evitamos esse termo."
        ),
    ),
    Question(
        name="q_max_age",
        key="max_age",
        type="count",
        wordings={
            NaturalnessLevel.N0: "Qual e o maior valor da coluna age na tabela adult?",
            NaturalnessLevel.N1: "Qual a maior idade registrada no censo?",
            NaturalnessLevel.N2: "Qual a idade da pessoa mais velha?",
            NaturalnessLevel.N3: "Quantos anos tem o adulto mais velho da nossa base?",
        },
    ),
    Question(
        name="q_distinct_workclass",
        key="distinct_workclass",
        type="count",
        wordings={
            NaturalnessLevel.N0: (
                "Quantos valores distintos de workclass aparecem na tabela adult? "
                "Ignore valores nulos."
            ),
            NaturalnessLevel.N1: "Quantas categorias diferentes de tipo de trabalho existem nos dados?",
            NaturalnessLevel.N2: "Quantos tipos distintos de vinculo empregaticio temos na amostra?",
            NaturalnessLevel.N3: "Em quantas modalidades de trabalho as pessoas se enquadram?",
        },
        ambiguity_note=(
            "N1-N3 nao mencionam 'ignore nulos' — esperamos que o modelo "
            "infira pelo dominio da pergunta. GT exclui nulos."
        ),
    ),
    Question(
        name="q_top_education",
        key="top_education",
        type="string",
        wordings={
            NaturalnessLevel.N0: (
                "Qual valor de education aparece mais vezes na tabela adult? "
                "Responda com o valor exato."
            ),
            NaturalnessLevel.N1: "Qual o nivel de escolaridade mais comum entre as pessoas?",
            NaturalnessLevel.N2: "Qual a formacao predominante na amostra?",
            NaturalnessLevel.N3: "Qual e o perfil educacional mais frequente dessa populacao?",
        },
        ambiguity_note=(
            "GT e o valor categorico exato (ex.: 'HS-grad'). N2/N3 podem "
            "induzir o modelo a parafrasear ('ensino medio') — esperamos "
            "queda de accuracy especificamente por isso."
        ),
    ),
    Question(
        name="q_count_high_class",
        key="count_high_class",
        type="count",
        wordings={
            NaturalnessLevel.N0: "Quantas linhas têm class igual a '>50K' na tabela adult?",
            NaturalnessLevel.N1: "Quantas pessoas ganham mais de 50K por ano?",
            NaturalnessLevel.N2: "Quantos individuos estao na faixa de renda alta (>50K)?",
            NaturalnessLevel.N3: (
                "Na nossa amostra, quantos sao considerados de alta renda "
                "segundo o criterio do dataset?"
            ),
        },
        ambiguity_note=(
            "N3 depende do modelo conhecer/inferir que o dataset usa o "
            "threshold >50K como definicao de alta renda."
        ),
    ),
    Question(
        name="q_avg_hours_male",
        key="avg_hours_male",
        type="numeric",
        wordings={
            NaturalnessLevel.N0: (
                "Qual e a media de hours-per-week para linhas com sex igual a 'Male'?"
            ),
            NaturalnessLevel.N1: "Qual a media de horas trabalhadas por semana entre os homens?",
            NaturalnessLevel.N2: "Em media, quantas horas semanais os homens trabalham?",
            NaturalnessLevel.N3: (
                "Quanto tempo, em horas semanais, a forca de trabalho "
                "masculina dedica ao trabalho?"
            ),
        },
    ),
)


# ---------------------------------------------------------------------------
# TPC-H subset — 7 questions × 4 levels = 28 wordings
#
# Multi-table star schema:
#   - partsupp (fact)  — has FK ps_suppkey -> supplier, ps_partkey -> part
#   - supplier (dim1)  — s_suppkey, s_name
#   - part (dim2)      — p_partkey, p_name
# Metric column on fact: ps_supplycost.
#
# ---------------------------------------------------------------------------

TPCH_QUESTIONS: tuple[Question, ...] = (
    Question(
        name="q_count",
        key="count",
        type="count",
        wordings={
            NaturalnessLevel.N0: "Quantas linhas existem na tabela partsupp?",
            NaturalnessLevel.N1: "Quantos registros temos no total de fornecimento de pecas?",
            NaturalnessLevel.N2: "Quantos itens de fornecimento estamos rastreando?",
            NaturalnessLevel.N3: "Quantas combinacoes peca-fornecedor estao ativas no nosso pipeline de suprimento?",
        },
    ),
    Question(
        name="q_top_product",
        key="top_entity2",
        type="string",
        wordings={
            NaturalnessLevel.N0: "Qual part aparece mais vezes em partsupp? Responda com o nome do part.",
            NaturalnessLevel.N1: "Qual peca aparece em mais registros de fornecimento? Responda com o nome.",
            NaturalnessLevel.N2: "Qual produto e o mais comum no nosso catalogo de fornecimento? Responda com o nome.",
            NaturalnessLevel.N3: "Qual SKU aparece com maior frequencia nos contratos de fornecimento? Responda com o nome do produto.",
        },
        ambiguity_note=(
            "GT e o nome literal de um product part (ex.: 'maroon papaya brown rosy red'). "
            "Tres ou mais valores podem empatar — o scorer aceita qualquer dos top-tied."
        ),
    ),
    Question(
        name="q_distinct",
        key="distinct_entity1",
        type="count",
        wordings={
            NaturalnessLevel.N0: "Quantos supplier distintos aparecem na tabela partsupp?",
            NaturalnessLevel.N1: "Quantos fornecedores diferentes aparecem nos registros de fornecimento?",
            NaturalnessLevel.N2: "Quantos parceiros fornecedores diferentes temos?",
            NaturalnessLevel.N3: "Quantos fornecedores ativos temos na nossa supply chain?",
        },
    ),
    Question(
        name="q_sum",
        key="sum_metric",
        type="numeric",
        wordings={
            NaturalnessLevel.N0: "Qual e a soma de todos os valores da coluna ps_supplycost em partsupp?",
            NaturalnessLevel.N1: "Qual o custo total de fornecimento somado?",
            NaturalnessLevel.N2: "Qual o valor total comprometido em fornecimento?",
            NaturalnessLevel.N3: "Qual o total investido em fornecimento de pecas?",
        },
    ),
    Question(
        name="q_lookup",
        key="max_entity1",
        type="string",
        wordings={
            NaturalnessLevel.N0: "Qual supplier tem o maior valor individual de ps_supplycost em partsupp? Responda com o nome.",
            NaturalnessLevel.N1: "Qual fornecedor tem o item de maior custo unitario? Responda com o nome.",
            NaturalnessLevel.N2: "Qual fornecedor opera o item mais caro do nosso catalogo? Responda com o nome.",
            NaturalnessLevel.N3: "Qual fornecedor tem o item de maior valor unitario na operacao? Responda com o nome.",
        },
        ambiguity_note=(
            "Requer JOIN partsupp -> supplier para retornar s_name. "
            "GT e o nome do supplier do registro com max(ps_supplycost)."
        ),
    ),
    Question(
        name="q_lookup_value",
        key="max_metric_value",
        type="numeric",
        wordings={
            NaturalnessLevel.N0: "Qual e o maior valor individual de ps_supplycost em partsupp?",
            NaturalnessLevel.N1: "Qual o custo unitario mais alto registrado?",
            NaturalnessLevel.N2: "Qual o item mais caro do nosso fornecimento?",
            NaturalnessLevel.N3: "Qual o valor unitario mais alto da nossa operacao de fornecimento?",
        },
    ),
    Question(
        name="q_avg",
        key="avg_metric",
        type="numeric",
        wordings={
            NaturalnessLevel.N0: "Qual e a media da coluna ps_supplycost em partsupp?",
            NaturalnessLevel.N1: "Qual o custo medio de fornecimento?",
            NaturalnessLevel.N2: "Qual o preco medio do nosso fornecimento?",
            NaturalnessLevel.N3: "Qual o ticket medio de custo unitario na nossa operacao?",
        },
    ),
)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

_CATALOGS: dict[str, tuple[Question, ...]] = {
    "adult-census": ADULT_QUESTIONS,
    "adult": ADULT_QUESTIONS,
    "tpch": TPCH_QUESTIONS,
    "tpch-sf001": TPCH_QUESTIONS,
}


def get_catalog(dataset: str) -> tuple[Question, ...]:
    if dataset not in _CATALOGS:
        raise ValueError(
            f"Unknown dataset {dataset!r}. "
            f"Known: {sorted(set(_CATALOGS))}"
        )
    cat = _CATALOGS[dataset]
    if not cat:
        raise ValueError(
            f"Catalog for {dataset!r} is empty (not yet defined)."
        )
    return cat
