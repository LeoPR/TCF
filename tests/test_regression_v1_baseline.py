"""Suite de regressao byte-canonical pra v1.0 baseline.

Os snapshots verificam tamanho, conteúdo UTF-8 e round-trip por dataset.
O cabeçalho de D17a também protege o layout multi-coluna (ADR-0032).

Regressao byte-canonical REAL-WORLD (colunas free-text, regime
n_tam_est>=3) vive em test_real_world_snapshots.py — fixtures committadas
em datasets/samples/ (frozen, portaveis, NAO dependem de Z:). Gate
obrigatorio pra mudancas em HCC/prune.
"""

from __future__ import annotations

import csv
from hashlib import sha256
import inspect
from pathlib import Path

import pytest

import tcf
from tcf import encode, decode


ROOT = Path(__file__).resolve().parent.parent
DATASETS = ROOT / "datasets" / "synthetic"


# Superficie de API publica. Sob ADR-0024/0028 (pre-1.0) a adicao e' ADITIVA —
# atualizar esta lista ao exportar algo novo. Bump de versao (0.7.1 -> 0.8.0,
# #TCF.8 vira default; ADR-0032/0028) acontece no release, nao a cada export.
EXPECTED_PUBLIC_API = {
    "encode",
    "decode",
    "SideOutputs",
    "build_schema",
    "TableSchema",
    "ColumnSchema",
    "TemplatedCheckedSpec",
    "TemplatedPaddedSpec",
    "SPEC_CPF",
    "SPEC_CNPJ",
    "SPEC_IP",
    # o registry name->spec e' a fonte do `schema=` por string (ADR-0047).
    "SPEC_DATA_ISO",
    "SPEC_INT_PAD",
    "SPEC_REGISTRY",
    "PipelineConfig",
    "view",  # camada read-only lazy/consultavel (A4, plano 0.8)
    "LazyTCF",  # A4
    "Filtered",  # A4
    # encode_hierarchical REMOVIDO do publico (Passo 2, API unica 2026-07-23): encode() rota
    # entrada aninhada pro .8H; o dev usa so' encode/decode (simetrico ao decode).
    # encode_table/decode_table APOSENTADOS 2026-06-24 (T-CODE-LEGACY-PRUNE-PRE-07)
}


class TestPublicAPISurface:
    """ADR-0017: API publica congelada. Contrato enforced por test."""

    def test_all_matches_expected(self):
        assert set(tcf.__all__) == EXPECTED_PUBLIC_API, (
            "tcf.__all__ divergiu da API publica congelada (ADR-0017). "
            "Adicionar/remover export requer atualizar EXPECTED_PUBLIC_API + "
            "bump de versao + nota no ADR.\n"
            f"  faltando: {EXPECTED_PUBLIC_API - set(tcf.__all__)}\n"
            f"  extra:    {set(tcf.__all__) - EXPECTED_PUBLIC_API}"
        )

    def test_all_symbols_importable(self):
        """Cada nome em __all__ deve existir como atributo do modulo."""
        for name in tcf.__all__:
            assert hasattr(tcf, name), f"tcf.__all__ lista '{name}' mas nao existe"

    def test_version_pre_1_0(self):
        # Pré-1.0 (ADR-0024): pacote em 0.x, minor acompanha o formato
        # (#TCF.8 -> 0.8.x, ADR-0032/0028); patch e' livre pra fixes sem
        # mudanca de emissao. PyPI publica no go do owner.
        #
        # 0.8.5: patch de correcao (BUG-SEQRLE-DIGITO-UNICODE). O wire so' muda para a
        # entrada que antes voltava corrompida, que deixa de ir ao seq-RLE e sai literal;
        # a gramatica e' a mesma, entao o minor fica. Os gates byte-canonicos (D1-D9,
        # D17a, real-world) nao re-pinaram.
        assert tcf.__version__ == "0.8.5"

    # CONGELAMENTO DO .8 ("terminar o .8 com as formalidades e
    # congelar parametros, header e corpo"). Este pin e' o "congelar PARAMETROS"
    # como artefato executavel — nome, ordem, kind e default de cada parametro
    # das duas portas. Header e corpo ja' estao pinados pelos gates
    # byte-canonicos (D1-D9/D17a/real-world) + spec docs/algorithms/TCF-format.
    # Mudar assinatura = re-pin DELIBERADO aqui + registro (ADR/vigencia).
    ENCODE_SIGNATURE_FROZEN = [
        ("data", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("schema", "KEYWORD_ONLY", None),  # ADR-0047 (parametro unico de spec)
        ("side_outputs", "KEYWORD_ONLY", None),
        ("parallel", "KEYWORD_ONLY", False),
        ("layers", "KEYWORD_ONLY", None),
        ("fallback", "KEYWORD_ONLY", True),
        ("min_header", "KEYWORD_ONLY", True),
        ("min_len", "KEYWORD_ONLY", None),
        ("sort_by", "KEYWORD_ONLY", None),
        ("name", "KEYWORD_ONLY", None),
        ("stamp", "KEYWORD_ONLY", None),
        ("drop_names", "KEYWORD_ONLY", False),
    ]
    DECODE_SIGNATURE_FROZEN = [
        ("tcf_text", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("schema", "KEYWORD_ONLY", None),  # ADR-0047, simetrico ao encode
        ("max_length", "KEYWORD_ONLY", None),
    ]

    @pytest.mark.parametrize(
        "fn_name,frozen",
        [
            ("encode", ENCODE_SIGNATURE_FROZEN),
            ("decode", DECODE_SIGNATURE_FROZEN),
        ],
    )
    def test_assinatura_publica_congelada(self, fn_name, frozen):
        atual = [
            (p.name, p.kind.name, p.default)
            for p in inspect.signature(getattr(tcf, fn_name)).parameters.values()
        ]
        assert atual == frozen, (
            f"assinatura de tcf.{fn_name} divergiu do congelamento do .8. "
            f"Mudanca de parametro exige re-pin deliberado + "
            f"registro.\n  congelada: {frozen}\n  atual:     {atual}"
        )


D1_D9_BYTES_FROZEN = {
    "D1-emails-simples": 125,
    "D2-emails-quote-id": 173,
    "D3-stress-substring": 184,
    "D4-caos-mix": 120,
    "D5-padroes-multiplos": 267,
    "D6-poucos-em-ruido": 274,
    "D7-aninhamento": 222,
    "D8-cabeca-cauda": 107,
    "D9-frequencia-alta": 73,
}

WIRE_SHA256 = {
    "D1-emails-simples": "5a5330c130380472fffa92548f7df992f0bcbe20e4610363e6fa4ccf86fbe9e3",  # pragma: allowlist secret
    "D2-emails-quote-id": "24af767292ff80a39f3f22d7070e0ab7c4bb94e5ebdfc6f6aa908da2d2643e87",  # pragma: allowlist secret
    "D3-stress-substring": "92fa8e8db283d80d5d5cf8d387a9de9e8f9df87f829d796b918d4a80b63c58f3",  # pragma: allowlist secret
    "D4-caos-mix": "09a0ad47efe0ff7233757476121f65a003cbf68fc156d79a62b52d76ad90c418",  # pragma: allowlist secret
    "D5-padroes-multiplos": "c8c6ce8114eaefe551352cfceae33743829cef8fc2b8e1dba188f61c9aedd8f7",  # pragma: allowlist secret
    "D6-poucos-em-ruido": "39186173d216d37831161c13f1a547eec6b450fb2b74c1997b4db59c6943ecb7",  # pragma: allowlist secret
    "D7-aninhamento": "c2fa7469566adf9d83c36a92adae9cc615aaebca8c437c7e7f4f3e5518fc3fcf",  # pragma: allowlist secret
    "D8-cabeca-cauda": "70c7009b345376fa146667322aaa35c45d240c0a92deb888b5ef2e9ae9b35c1c",  # pragma: allowlist secret
    "D9-frequencia-alta": "8657265dfa88c5696ddfe503d6ea5332ed89762b3ee19710a443c18de2687be0",  # pragma: allowlist secret
    "D17a": "387aa943d43f38aa279fb7e358bd2a6dadb74a3918b3e60c89e83ffd8890a01d",  # pragma: allowlist secret
}
D17A_INVARIANT = 300


def _load_single_col(name: str) -> list[str]:
    with (DATASETS / f"{name}.csv").open(encoding="utf-8") as f:
        r = csv.reader(f)
        next(r)
        return [row[0] for row in r if row]


def _load_multi_col(name: str) -> dict[str, list[str]]:
    with (DATASETS / f"{name}.csv").open(encoding="utf-8") as f:
        r = csv.reader(f)
        header = next(r)
        cols = {h: [] for h in header}
        for row in r:
            for h, v in zip(header, row):
                cols[h].append(v)
    return cols


class TestD1D9ByteCanonical:
    """D1-D9 cada um com snapshot frozen."""

    @pytest.mark.parametrize("name,expected_bytes", list(D1_D9_BYTES_FROZEN.items()))
    def test_byte_count_matches_snapshot(self, name, expected_bytes):
        values = _load_single_col(name)
        text = encode(values)
        assert decode(text) == values, f"RT broken em {name}"
        actual = len(text.encode("utf-8"))
        assert actual == expected_bytes, (
            f"{name}: esperado {expected_bytes}B, obteve {actual}B "
            f"(regressao byte-canonical — atualizar snapshot OU investigar src/tcf)"
        )

        assert sha256(text.encode("utf-8")).hexdigest() == WIRE_SHA256[name]


class TestD17AInvariant:
    def test_d17a_exact_baseline(self):
        cols = _load_multi_col("D17a-multi-column-mixed")
        text = encode(cols)
        assert decode(text) == cols
        assert sha256(text.encode("utf-8")).hexdigest() == WIRE_SHA256["D17a"]
        actual = len(text.encode("utf-8"))
        assert actual == D17A_INVARIANT, (
            f"D17a baseline (300B, #TCF.8M) mudou: obteve {actual}B. Re-pina so' se a "
            f"mudanca de formato for INTENCIONAL (ADR-0024/0025)."
        )

        magic = "#TCF.8M"
        line0 = text.split("\n", 1)[0]
        assert line0.startswith(magic), f"shebang invalido: {line0[:12]!r}"
        # #TCF.8M: meta INLINE (sem prefixo '# '); ultima coluna bare (sem '=')
        meta = line0[len(magic) :]
        assert not meta.startswith("# ")
        pairs = meta.split(",")
        assert len(pairs) == 4
        assert all("=" in p for p in pairs[:-1])
        assert "=" not in pairs[-1]
