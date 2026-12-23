"""Regressão de tamanho UTF-8 e round-trip em colunas reais.

As amostras versionadas cobrem texto com alta cardinalidade e n_tam_est >= 3,
regime que os sintéticos D1-D9 e D17a não discriminam sozinhos.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from tcf import encode, decode


ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "datasets" / "samples"


# Bytes baseline congelados (src/tcf canonical).
# Cada fixture provou DIVERGIR no candidato #03 (regime n_tam_est>=3) e
# MANTER no #15 — ver lab 2026-05-31-regression-real-world/REPORT.md.
REAL_WORLD_BYTES_FROZEN = {
    "retail-description-2k": (27588, "online-retail/description-2k.csv"),
    "retail-stockcode-2k":   (11237, "online-retail/stockcode-2k.csv"),
    "lineitem-comment-2k":   (50605, "tpch-sf001/lcomment-2k.csv"),
}

REAL_WORLD_TOTAL = 89430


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
    """Snapshot byte-count + RT pra colunas free-text reais (gate n_tam_est>=3)."""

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

    def test_total_invariant(self):
        # Cada tamanho é verificado no wire do próprio caso.
        assert sum(size for size, _ in REAL_WORLD_BYTES_FROZEN.values()) == REAL_WORLD_TOTAL
