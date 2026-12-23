"""Proportional stratified sampling of complete rows, shared with FK sampling."""

from __future__ import annotations

import heapq
import json
import random
from collections import defaultdict

from .._stratify_metrics import compute_stratification_metrics, format_metrics_summary
from .volume import target_rows


def _allocate(sizes, target):
    """Round quotas to an exact total with one per stratum when feasible."""
    total = sum(sizes)
    minimum = int(target >= len(sizes))
    quotas = [target * n for n in sizes]
    allocations = [max(minimum, q // total) for q in quotas]
    diff = target - sum(allocations)
    if not diff:
        return allocations

    # Correct the largest rounding error first. A dominant group may need to
    # give up several seats to cover rare groups. Ties follow stable key order.
    step = 1 if diff > 0 else -1
    bounds = sizes if step > 0 else [minimum] * len(sizes)
    heap = [
        (step * (count * total - quotas[i]), i)
        for i, count in enumerate(allocations)
        if count != bounds[i]
    ]
    heapq.heapify(heap)
    for _ in range(abs(diff)):
        error, i = heapq.heappop(heap)
        allocations[i] += step
        if allocations[i] != bounds[i]:
            heapq.heappush(heap, (error + total, i))
    return allocations


def sample_indices(rows, column, size, seed, trace, table):
    """Keep row order until the ordering stage. Report the actual selection."""
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[row[column]].append(i)
    keys = sorted(groups, key=lambda k: (k is None, str(k)))
    counts = {k: len(groups[k]) for k in keys}
    targets = _allocate(list(counts.values()), size)
    rng = random.Random(seed)
    indices = []
    for key, n in zip(keys, targets):
        pool = groups[key]
        indices.extend(pool if n == len(pool) else rng.sample(pool, n))
    indices.sort()
    trace.append(
        f"stratify: {table} by '{column}' PROPORTIONAL ({len(keys)} groups, {len(indices)}/{len(rows)})"
    )
    metrics = compute_stratification_metrics(counts, dict(zip(keys, targets)))
    trace.append(f"stratify_metrics: {format_metrics_summary(metrics)}")
    trace.append(
        f"METRICS_JSON: {json.dumps({'stratify_by': column, 'table': table, **metrics})}"
    )
    return indices


def apply(reader, tables, request, trace):
    column = request.stratify_by
    if column is None or request.fk_preserving:
        return tables

    result = dict(tables)
    for name, rows in tables.items():
        if not rows:
            continue
        if column not in rows[0]:
            trace.append(f"stratify: WARNING column '{column}' not in {name}, skipping")
            continue
        size = target_rows(len(rows), request.volume)
        indices = sample_indices(rows, column, size, request.seed, trace, name)
        result[name] = [rows[i] for i in indices]
    return result
