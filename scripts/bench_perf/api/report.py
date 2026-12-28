"""Recalculate contrasts from per-input aggregates. No hubs, native modules or network."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median


def signs(ratios):
    """Two-sided exact sign test of a paired ratio against one."""
    wins = sum(r < 1 for r in ratios)
    losses = sum(r > 1 for r in ratios)
    n = wins + losses
    tail = sum(math.comb(n, i) for i in range(min(wins, losses) + 1)) / 2**n
    return dict(
        wins=wins,
        losses=losses,
        ties=len(ratios) - n,
        p=min(1, 2 * tail),
        median=median(ratios),
        low=min(ratios),
        high=max(ratios),
    )


def wan(app_ms, size, mbps, rtt):
    if mbps <= 0 or min(app_ms, size, rtt) < 0:
        raise ValueError("invalid network parameters")
    return rtt + app_ms + 0.008 * size / mbps


def crossover(saved_bytes, extra_ms):
    """Compare a candidate against JSON over positive bandwidths."""
    if saved_bytes > 0 and extra_ms > 0:
        return {"below_mbps": 0.008 * saved_bytes / extra_ms}
    if saved_bytes < 0 and extra_ms < 0:
        return {"above_mbps": 0.008 * saved_bytes / extra_ms}
    if saved_bytes == extra_ms == 0:
        return "tie"
    return "all" if saved_bytes >= 0 and extra_ms <= 0 else "none"


def network(data):
    model = {}
    for path, obs in data["http"].items():
        _, key, name, mode = path.split("/")
        ref = "json-gz" if name.endswith("-gz") else "json"
        profiles = data["cases"][key]["profiles"]
        size = profiles[name]["bytes"]
        saved = profiles[ref]["bytes"] - size
        baseline = data["http"][f"/{key}/{ref}/{mode}"]
        extra = obs["app_ms"] - baseline["app_ms"]
        model[path] = dict(
            saved_bytes=saved,
            extra_ms=extra,
            prefer=crossover(saved, extra),
            ms={
                f"{rtt}ms/{rate}Mbps": wan(obs["app_ms"], size, rate, rtt)
                for rtt in (5, 40, 150)
                for rate in (1, 10, 100)
            },
        )
    return model


def center(records):
    """Median per numeric field, excluding inapplicable measures."""
    groups = defaultdict(list)
    for row in records:
        for k, v in row.items():
            groups[k].append(v)
    return {k: median(vals) for k, vals in groups.items()}


def primary(cases, observed):
    ratios = {}
    for ds in observed:
        pages = [
            m["profiles"]
            for m in cases.values()
            if m["source"] == ds and m["kind"] == "page" and m["n"] == 30
        ]
        if len(pages) != 7:
            raise ValueError(f"{ds} needs seven pairs")
        ratios[ds] = median(p["tcf-gz"]["bytes"] / p["json-gz"]["bytes"] for p in pages)
    return dict(by_source=ratios, **signs(list(ratios.values())))


def interaction(ns):
    def speed(name):
        return ns[name + "/py"] / ns[name + "/native"]

    out = dict(
        json_speedup=speed("json"),
        tcf_speedup=speed("tcf"),
        relative_native=ns["tcf/native"] / ns["json/native"],
        relative_py=ns["tcf/py"] / ns["json/py"],
        ratio_of_ratios=speed("json") / speed("tcf"),
    )
    if "noseq/py" in ns:
        out.update(
            seq_py=ns["tcf/py"] / ns["noseq/py"],
            seq_native=ns["tcf/native"] / ns["noseq/native"],
            seq_interaction=speed("noseq") / speed("tcf"),
        )
    return out


def summarize(data):
    """Pair before aggregation. Give each observed source the same weight."""
    cases, observed = data["cases"], data["observed"]
    sizes = defaultdict(lambda: defaultdict(list))
    shapes = defaultdict(list)
    queries = defaultdict(list)
    factors = []
    for key, m in cases.items():
        ds = m["source"]
        if ds not in observed:
            continue
        label = str(m["n"]) if m["kind"] == "page" else m["kind"]
        if "tvd_group" in m and m["draw"] == 0:
            shapes[label].append({k: m[k] for k in ("tvd_group", "tvd_pair")})
        for name, profile in m["profiles"].items():
            ref = m["profiles"]["json-gz" if name.endswith("-gz") else "json"]
            col = m["profiles"].get("col-gz" if name.endswith("-gz") else "col")
            control = (
                {"relative_col_bytes": profile["bytes"] / col["bytes"]} if col else {}
            )
            sizes[(label, name)][ds].append(
                dict(
                    **profile,
                    **control,
                    relative_bytes=profile["bytes"] / ref["bytes"],
                    relative_time=profile["total_ms"] / ref["total_ms"],
                    extra_ms=profile["total_ms"] - ref["total_ms"],
                )
            )
        if key in data["queries"]:
            queries[label].append(data["queries"][key]["ms"])
        if key in data["factorial"]:
            factors.append(data["factorial"][key]["ns"])
    panels = defaultdict(dict)
    for (label, name), by_source in sizes.items():
        rows = [center(entries) for entries in by_source.values()]
        panels[label][name] = dict(
            sources=len(rows),
            faster=sum(r["relative_time"] < 1 for r in rows),
            **center(rows),
        )
    return dict(
        primary=primary(cases, observed),
        panels=panels,
        shapes={k: center(rows) for k, rows in shapes.items()},
        queries={k: center(rows) for k, rows in queries.items()},
        factorial=center(interaction(ns) for ns in factors),
        factorial_write_ms={k: ns / 1e6 for k, ns in center(factors).items()},
        network=network(data),
        startup=data["startup"],
    )


if __name__ == "__main__":
    print(
        json.dumps(
            summarize(json.loads(Path(sys.argv[1]).read_bytes())),
            indent=2,
            allow_nan=False,
        )
    )
