"""Compare equivalent answers from UTF-8 and from reusable state."""

import json
from collections import Counter
from functools import partial

from tcf import view

from .measure import canonical, load, measure_jobs, require, suffix

SUM_FIELD = {
    "adult-census": "age",
    "wine-quality": "quality",
    "beijing-pm25": "TEMP",
    "online-retail": "Quantity",
    "tpch-sf001": "o_totalprice",
}


def plan(rows, meta):
    group, field = meta["group"], meta["field"]
    projection = [group, field]
    freq = Counter(r[group] for r in rows)
    keys = [k for k in freq if k is not None]
    require(keys and "__absent__" not in freq, "bad filter")
    ops = {
        "count": (len, lambda v: v.count()),
        "group": (
            lambda items: dict(Counter(r[group] for r in items)),
            lambda v: v.group_count(group),
        ),
        "projection": (
            lambda items: [{k: r[k] for k in projection} for r in items],
            lambda v: v.select(projection),
        ),
    }
    selectivity = {}
    filters = {
        "mode": max(keys, key=freq.get),
        "rare": min(keys, key=freq.get),
        "miss": "__absent__",
    }
    for name, key in filters.items():
        ops[name] = (
            lambda items, key=key: [
                {k: r[k] for k in projection} for r in items if r[group] == key
            ],
            lambda v, key=key: v.where(group, key).select(projection),
        )
        selectivity[name] = freq[key] / len(rows)
    number = SUM_FIELD.get(meta["source"])
    if number:
        ops["sum"] = (
            lambda items: sum(
                (float(r[number]) for r in items if r[number] is not None), 0.0
            ),
            lambda v: v.sum(number),
        )
    return ops, selectivity


def check_answer(expected, value):
    if isinstance(expected, dict):
        require(expected == value, "GROUP BY mismatch")
    else:
        require(canonical(expected) == canonical(value), "query mismatch")


def open_view(raw):
    return view(raw.decode())


def query_case(root, key, meta):
    rows, _ = load(root, key, meta)
    ops, selectivity = plan(rows, meta)
    answers = {}
    touched = {}
    tasks = {}
    for op, (ref, lazy) in ops.items():
        expected = ref(rows)
        answers[op] = expected
        check = partial(check_answer, expected)
        for name in ("json", "tcf", "quick"):
            raw = (
                root / "intermediates" / (f"{key}.{name}" + suffix(name))
            ).read_bytes()
            factory, fn = (json.loads, ref) if name == "json" else (open_view, lazy)
            state = factory(raw)
            check(fn(state))
            if name != "json":
                touched[f"{op}/{name}"] = list(state.touched)

            # Fresh construction is part of this call. Reuse warms only this operation.
            def fresh(factory=factory, fn=fn, raw=raw):
                return fn(factory(raw))

            tasks[f"{op}/{name}/fresh"] = fresh, check
            tasks[f"{op}/{name}/reuse"] = partial(fn, state), check
    (root / "outputs" / f"{key}.answers.json").write_bytes(canonical(answers))
    return dict(
        selectivity=selectivity,
        touched=touched,
        ns=measure_jobs(tasks, 9, key + "-queries"),
    )


def run(root, manifest):
    results = {}
    for key, m in manifest.items():
        if m["kind"] == "page" and m["draw"] == 0 and m["n"] in (1, 30, 100, 1000):
            results[key] = query_case(root, key, m)
    (root / "outputs" / "queries.json").write_bytes(canonical(results))
