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


# O conjunto público e a assinatura do formato são contratos independentes.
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
    # entrada aninhada pro #TCF1H; o dev usa so' encode/decode (simetrico ao decode).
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

    def test_release_version_and_format(self):
        from tcf.wire import FORMAT_VERSION, MAGIC_BASE

        # Package and on-disk format have independent version numbers.
        assert tcf.__version__ == "1.0.1"
        assert FORMAT_VERSION == (1, 0)
        assert MAGIC_BASE == "#TCF1"
        assert encode(["abc", "abcd"]) == "#TCF1\nabc\n1d\n"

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
    "D1-emails-simples": 124,
    "D2-emails-quote-id": 172,
    "D3-stress-substring": 183,
    "D4-caos-mix": 119,
    "D5-padroes-multiplos": 266,
    "D6-poucos-em-ruido": 273,
    "D7-aninhamento": 221,
    "D8-cabeca-cauda": 106,
    "D9-frequencia-alta": 72,
}

WIRE_SHA256 = {
    "D1-emails-simples": "6075873d0f16a98cb86fb2e7bc4eae5117e6e62d119233007e22e9c55971f538",  # pragma: allowlist secret
    "D2-emails-quote-id": "a38fff5a1f647ee4f434c491d78aff69ccf379f3126ad10e131d2fc0e59fdee9",  # pragma: allowlist secret
    "D3-stress-substring": "15f1212ee333dfef5a35fd1fe3fe060931b519bf7f136505660fbcebe6838565",  # pragma: allowlist secret
    "D4-caos-mix": "49c8552248fe4b1d13ffc91b75ca3ac7278af7b276d7960b24522e2a3395aa4d",  # pragma: allowlist secret
    "D5-padroes-multiplos": "f71358d99f94876c5797305899f7199d4846f63fd5cb5752217dc7165bcbb539",  # pragma: allowlist secret
    "D6-poucos-em-ruido": "44fd2e9bb0830683e315dcfc7f4ca6f4cfb1a5b05baa558e77809ea48a8b658b",  # pragma: allowlist secret
    "D7-aninhamento": "ef6636cee1028fd89a820f0ead8c19c0801d9afcf8760f4e974acce70716bf61",  # pragma: allowlist secret
    "D8-cabeca-cauda": "58616768ecbd032912200f923be976ed42a2ada827222a537bbbdf32ecb1de4f",  # pragma: allowlist secret
    "D9-frequencia-alta": "59cd95adf05cdeb53918e255a5a9131d94f120181e5b944d23127581f7810c69",  # pragma: allowlist secret
    "D17a": "2105edaeca92726a64eed8275636af86ee0e39b55d830a23e89aca8cb5790bff",  # pragma: allowlist secret
}
D17A_INVARIANT = 299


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
            f"D17a baseline (#TCF1M) mudou: obteve {actual}B. Re-pina so' se a "
            f"mudanca de formato for INTENCIONAL (ADR-0024/0025)."
        )

        magic = "#TCF1M"
        line0 = text.split("\n", 1)[0]
        assert line0.startswith(magic), f"shebang invalido: {line0[:12]!r}"
        # #TCF1M: meta INLINE (sem prefixo '# '); ultima coluna bare (sem '=')
        meta = line0[len(magic) :]
        assert not meta.startswith("# ")
        pairs = meta.split(",")
        assert len(pairs) == 4
        assert all("=" in p for p in pairs[:-1])
        assert "=" not in pairs[-1]
