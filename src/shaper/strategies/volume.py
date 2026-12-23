"""Volume strategy — sample N rows or a fraction from each table.

- volume=100   → 100 rows sampled at random, kept in natural order
- volume=0.1   → 10% of rows
- volume=None  → all rows (passthrough)
- volume=0     → empty (with trace warning)

Always samples with random.Random(request.seed), whatever the order.
Runs before the orderer, and skips when fk_preserving is active.
"""

from __future__ import annotations

import random


def target_rows(total, volume):
    if volume is None:
        return total
    if isinstance(volume, float):
        return round(total * volume)
    return min(total, volume)


def apply(reader, tables, request, trace):
    # Skip when FK-preserving strategy is active — it handles volume with integrity
    if getattr(request, "fk_preserving", False):
        trace.append(
            "volume: SKIP (fk_preserving active, handled by fk_preserving strategy)"
        )
        return tables

    vol = request.volume

    if vol is None:
        trace.append("volume: None (all rows)")
        return tables

    result = {}
    for name, rows in tables.items():
        n_total = len(rows)

        # Stratification already applied the requested fraction to this table.
        if rows and request.stratify_by is not None and request.stratify_by in rows[0]:
            result[name] = rows
            continue
        n_target = target_rows(n_total, vol)

        if n_target == 0:
            trace.append(f"volume: {name} -> 0 rows (WARNING: empty)")
            result[name] = []
            continue

        if n_target >= n_total:
            trace.append(f"volume: {name} -> {n_total} rows (all, volume >= total)")
            result[name] = rows
            continue

        # Sample deterministically using seed
        rng = random.Random(request.seed)
        indices = sorted(rng.sample(range(n_total), n_target))
        result[name] = [rows[i] for i in indices]
        trace.append(
            f"volume: {name} -> {n_target} of {n_total} rows (seed={request.seed})"
        )

    return result
