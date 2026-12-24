"""Regressão de conteúdo UTF-8, tamanho e round-trip em colunas do varejo e TPC-H.

As amostras versionadas cobrem texto com alta cardinalidade e n_tam_est >= 3,
regime que os sintéticos D1-D9 e D17a não discriminam sozinhos.
"""

from __future__ import annotations

import csv
from hashlib import sha256
from pathlib import Path

import pytest

from tcf import encode, decode


ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "datasets" / "samples"


# O tamanho mostra a variação de custo. O digest detecta trocas de mesmo tamanho.
REAL_WORLD_BYTES_FROZEN = {
    "retail-description-2k": (27587, "online-retail/description-2k.csv"),
    "retail-stockcode-2k": (11236, "online-retail/stockcode-2k.csv"),
    "lineitem-comment-2k": (50604, "tpch-sf001/lcomment-2k.csv"),
}

REAL_WORLD_SHA256 = {
    "retail-description-2k": "bd53ad11b4622241623063df2d029a9ebebb69233ca7e619a4ae86557a5810d2",  # pragma: allowlist secret
    "retail-stockcode-2k": "cdfc403ee7519849e82ca63c13094d3383475c6c2e58ac2155aa11d43c26b545",  # pragma: allowlist secret
    "lineitem-comment-2k": "bfeae26c2c8eb6a94ee9ae525b8a77fbf5ffc69a3130f4f59b42665be802f839",  # pragma: allowlist secret
}


def _load_single_col(rel: str) -> list[str]:
    path = SAMPLES / rel
    assert path.exists(), (
        f"fixture ausente: {path}\n"
        f"Regenerar via experiments/lab/dirty/2026-05-31-regression-real-world/"
        f"make_fixtures.py (requer Z:)"
    )
    with path.open(encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        next(r)  # header
        return [row[0] for row in r if row]


class TestRealWorldByteCanonical:
    """Texto canônico, tamanho e reconstrução para n_tam_est >= 3."""

    @pytest.mark.parametrize(
        "name,expected_bytes,rel",
        [(k, v[0], v[1]) for k, v in REAL_WORLD_BYTES_FROZEN.items()],
    )
    def test_byte_count_matches_snapshot(self, name, expected_bytes, rel):
        values = _load_single_col(rel)
        text = encode(values)
        assert decode(text) == values, f"RT broken em {name}"
        actual = len(text.encode("utf-8"))
        assert actual == expected_bytes, (
            f"{name}: esperado {expected_bytes}B, obteve {actual}B "
            f"(regressao byte-canonical REAL-WORLD — regime n_tam_est>=3; "
            f"investigar src/tcf OU atualizar snapshot com ADR)"
        )
        assert sha256(text.encode("utf-8")).hexdigest() == REAL_WORLD_SHA256[name]
