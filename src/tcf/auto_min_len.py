"""Escolha do comprimento mínimo de afixo para o OBAT (ADR-0010)."""

from __future__ import annotations

from tcf.column_features import ColumnFeatures


def detect_min_len_from_features(features: ColumnFeatures) -> int:
    """Usa o mínimo padrão em amostras pequenas ou com pouca diversidade."""
    card = features.cardinality
    if features.n_rows < 100 or card < 0.2:
        return 3

    avg_len = features.avg_len
    if avg_len >= 25 or (avg_len >= 8 and card >= 0.4):
        return 6
    if avg_len >= 5 and features.is_numeric and card >= 0.8:
        return 6
    return 4 if avg_len >= 3 else 3
