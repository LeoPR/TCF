"""Estatísticas da coluna compartilhadas pela escolha de min_len e pela
detecção de cadência (ADR-0010 e ADR-0008).
"""

from __future__ import annotations

from dataclasses import dataclass


def _is_numeric_string(v: str) -> bool:
    """Aceita int, float, negativos. Rejeita empty."""
    if not v:
        return False
    try:
        float(v)
        return True
    except (ValueError, TypeError):
        return False


@dataclass(frozen=True)
class ColumnFeatures:
    """Estatísticas imutáveis dos literais da coluna."""

    n_rows: int
    n_unicas: int
    avg_len: float
    cardinality: float
    is_numeric: bool
    sample: tuple[str, ...]  # tuple pra ser hashable (dataclass frozen)


def analyze_column(
    values: list[str], sample_size: int = 20, *, n_unicas: int | None = None
) -> ColumnFeatures:
    """Analisa os literais, reutilizando a contagem de distintos quando disponível.

    A média e a amostra incluem repetições. A amostra é numérica quando
    contém pelo menos um valor e todos admitem conversão para float.
    """
    n = len(values)
    if n == 0:
        return ColumnFeatures(
            n_rows=0,
            n_unicas=0,
            avg_len=0.0,
            cardinality=0.0,
            is_numeric=False,
            sample=(),
        )

    if n_unicas is None:
        n_unicas = len(set(values))
    avg_len = sum(map(len, values)) / n
    sample = tuple(values[: min(sample_size, n)])
    is_num = all(_is_numeric_string(v) for v in sample) if sample else False

    return ColumnFeatures(
        n_rows=n,
        n_unicas=n_unicas,
        avg_len=avg_len,
        cardinality=n_unicas / n,
        is_numeric=is_num,
        sample=sample,
    )
