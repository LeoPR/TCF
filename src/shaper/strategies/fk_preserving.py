"""Sample one fact table, then retain rows referenced by all selected children.

Foreign keys form a directed acyclic graph of selected tables. Each parent
is filtered once, after its children. Independent roots keep their rows.
"""

from __future__ import annotations

import random
from collections import defaultdict
from graphlib import TopologicalSorter

from .stratify import sample_indices
from .volume import target_rows


def apply(reader, tables, request, trace):
    if not request.fk_preserving or not tables:
        return tables

    meta = reader.metadata.get("tables", {})
    incoming = {name: [] for name in tables}
    order = TopologicalSorter()
    for name in tables:
        order.add(name)
        for column, ref in meta.get(name, {}).get("fk", {}).items():
            parent, key = ref.split(".")
            if parent not in tables:
                trace.append(
                    f"fk_preserving: WARN ref table {parent} not in tables, skipping filter"
                )
                continue
            incoming[parent].append((name, column, key))
            order.add(parent, name)

    # Cycles cannot be sampled parent-by-parent. Reject them before drawing rows.
    names = list(order.static_order())
    roots = [name for name in tables if not incoming[name]]
    fact_name = request.fact_table or max(
        roots,
        key=lambda name: (len(meta.get(name, {}).get("fk", {})), len(tables[name])),
    )
    if fact_name not in roots:
        raise ValueError(f"fact_table must be a selected root table, got {fact_name!r}")
    fact_rows = tables[fact_name]
    n_target = target_rows(len(fact_rows), request.volume)
    col = request.stratify_by
    if fact_rows and col is not None and col in fact_rows[0]:
        idx = sample_indices(fact_rows, col, n_target, request.seed, trace, fact_name)
        sampled_fact = [fact_rows[i] for i in idx]
    elif n_target == len(fact_rows):
        sampled_fact = fact_rows
    else:
        if col is not None:
            trace.append(f"fk_preserving: WARNING column '{col}' not in {fact_name}")
        idx = sorted(
            random.Random(request.seed).sample(range(len(fact_rows)), n_target)
        )
        sampled_fact = [fact_rows[i] for i in idx]
    trace.append(
        f"fk_preserving: {fact_name} sampled {len(sampled_fact)} of {len(fact_rows)} rows"
    )
    result = {**tables, fact_name: sampled_fact}
    for name in names:
        if not incoming[name]:
            continue
        required = defaultdict(set)
        for child, column, key in incoming[name]:
            required[key].update(
                r[column] for r in result[child] if r[column] is not None
            )
        rows = [
            r
            for r in tables[name]
            if any(r[key] in ids for key, ids in required.items())
        ]
        for key, ids in required.items():
            if ids.difference(r[key] for r in rows):
                raise ValueError(
                    f"fk_preserving: missing referenced values in {name}.{key}"
                )
        result[name] = rows
        trace.append(
            f"fk_preserving: {name} filtered {len(rows)} of {len(tables[name])} rows"
        )
    return result
