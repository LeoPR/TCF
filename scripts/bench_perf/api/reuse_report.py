"""Compute reusable service costs from paired measurements without any database."""

import json
import sys
from math import floor
from pathlib import Path
from statistics import mean, median


def context_cost(base, trained, dictionary, clients, extra=0):
    """Positive means fewer bytes over all messages. A resident dictionary costs zero."""
    if len(base) != len(trained) or not base or min(dictionary, clients, extra) < 0:
        raise ValueError("unpaired data or invalid overhead")
    n = len(base)
    delta = sum(base) - sum(trained) - extra * n
    return dict(
        saved=delta - dictionary * clients,
        first_profitable=floor(dictionary * n / delta) + 1 if delta > 0 else None,
    )


def context_panel(service):
    pages = service["pages"]
    if len(pages) != 32:
        raise ValueError("expected 32 test messages")
    out = {}
    for fmt, table in service["dictionaries"].items():
        base = [r["bytes"][fmt] for r in pages]
        trained = [r["bytes"][fmt + "-dict"] for r in pages]
        row = dict(
            plain=sum(base),
            trained=sum(trained),
            dictionary=table["bytes"],
            train_ms=table["train_ns"] / 1e6,
            prepare_ms=table["prepare_ns"] / 1e6,
        )
        for mode in ("", "-dict"):
            for op in ("write", "read"):
                row[op + mode] = (
                    median(median(r["ns"][fmt + mode + "/" + op]) for r in pages) / 1e6
                )
        for clients in (0, 1, 4, 32):
            for extra in (0, 64):
                result = context_cost(base, trained, table["bytes"], clients, extra)
                row[f"reduction-{clients}-{extra}"] = result["saved"] / sum(base)
                row[f"payoff-{extra}"] = result["first_profitable"]
        out[fmt] = row
    return out


def aggregate(rows):
    return {k: median(r[k] for r in rows) for k in rows[0]}


def summarize(data):
    sources = data["sources"]
    if len(sources) != 6:
        raise ValueError("expected six paired sources")
    sets = [s["dashboard"] for s in sources.values()]
    per_source = {k: context_panel(s["context"]) for k, s in sources.items()}
    domain = {}
    for fmt in next(iter(per_source.values())):
        rows = [s[fmt] for s in per_source.values()]
        domain[fmt] = aggregate(
            [{k: v for k, v in r.items() if not k.startswith("payoff")} for r in rows]
        )
        for clients in (0, 1, 4, 32):
            for extra in (0, 64):
                key = f"reduction-{clients}-{extra}"
                domain[fmt][f"wins-{clients}-{extra}"] = sum(r[key] > 0 for r in rows)
    # Pay the whole cache fill for each revision, averaged over requests for that revision.
    proj = {}
    groups = {}
    for name in sets[0]["group_bytes"]:
        groups[name] = dict(
            bytes=median(d["group_bytes"][name] for d in sets),
            read_ms=median(median(d["group_ns"][name]) for d in sets) / 1e6,
        )
    for name in sets[0]["projections"][0]["bytes"]:
        fmt = name.split("-")[0]
        entries = []
        for d in sets:
            jobs = d["projections"]
            if len(jobs) != 3:
                raise ValueError("missing projection")
            setup = median(d["setup_ns"][fmt]) / 1e6 if "-copy" in name else 0
            row = dict(
                setup=setup,
                retained=d["stored"].get(fmt, 0) if "-copy" in name else 0,
                bytes=mean(j["bytes"][name] for j in jobs),
                write=mean(median(j["ns"][name + "/write"]) for j in jobs) / 1e6,
                read=mean(median(j["ns"][name + "/read"]) for j in jobs) / 1e6,
            )
            entries.append(row)
        proj[name] = entries
    # Compare against the cheaper eligible JSON policy on each source at each rate.
    comparison = {}
    for mode in ("", "-z"):
        for n in (1, 10, 100, 1000, "ready"):
            for rate in (1, 10, 100):

                def cost(name, i):
                    r = proj[name + mode][i]
                    client = r["read"] + 0.008 * r["bytes"] / rate
                    return (
                        client if n == "ready" else client + r["write"] + r["setup"] / n
                    )

                policy = {}
                for candidate in ("tcf", "quick"):
                    ratios = []
                    for i in range(len(sets)):
                        baseline = min(cost(k, i) for k in ("json", "col", "col-copy"))
                        result = min(
                            cost(k, i) for k in (candidate, candidate + "-copy")
                        )
                        ratios.append(result / baseline)
                    policy[candidate] = dict(
                        median_ratio=median(ratios),
                        wins=sum(r < 1 for r in ratios),
                        ratios=dict(zip(sources, ratios)),
                    )
                comparison[f"{mode or 'raw'}/{n}/{rate}"] = policy
    payback = {}
    for fmt in ("tcf", "quick", "col"):
        for mode in ("", "-z"):
            values = {}
            for ds, direct, cached in zip(
                sources, proj[fmt + mode], proj[fmt + "-copy" + mode]
            ):
                saving = direct["write"] - cached["write"]
                values[ds] = floor(cached["setup"] / saving) + 1 if saving > 0 else None
            payback[fmt + mode] = values

    def trained_cost(source, fmt):
        row = source[fmt]
        return row["trained"] + row["dictionary"]

    return dict(
        trained_vs_col={
            fmt: median(
                trained_cost(src, fmt) / trained_cost(src, "col")
                for src in per_source.values()
            )
            for fmt in domain
        },
        server_payback=payback,
        context=domain,
        by_source=per_source,
        group=groups,
        projections={k: aggregate(v) for k, v in proj.items()},
        compare=comparison,
    )


def summarize_frames(data):
    if len(data) != 6:
        raise ValueError("expected six sources")
    result = {}
    for name in next(iter(data.values()))["projections"][0]["bytes"]:
        fmt = name.split("-")[0]
        rows = []
        for trial in data.values():
            p = trial["projections"]
            rows.append(
                dict(
                    bytes=mean(j["bytes"][name] for j in p),
                    write_ms=mean(median(j["ns"][name + "/write"]) for j in p) / 1e6,
                    read_ms=mean(median(j["ns"][name + "/read"]) for j in p) / 1e6,
                    cache_bytes=trial["stored"][fmt] if "-" in name else 0,
                    extra_prepare_ms=median(trial["setup_ns"][fmt]) / 1e6
                    if "-" in name
                    else 0,
                    ratio=mean(j["bytes"][name] for j in p)
                    / mean(j["bytes"][fmt] for j in p),
                )
            )
        result[name] = aggregate(rows)

    # Same source, same schedule and warm frame cache. Exclude the common RTT.
    def cost(trial, fmt, rate):
        tag = fmt + "-frames"
        return mean(
            (median(j["ns"][tag + "/write"]) + median(j["ns"][tag + "/read"])) / 1e6
            + 0.008 * j["bytes"][tag] / rate
            for j in trial["projections"]
        )

    for fmt in ("quick", "tcf"):

        def size_ratio(trial):
            pages = trial["projections"]
            return sum(j["bytes"][fmt + "-frames"] for j in pages) / sum(
                j["bytes"]["col-frames"] for j in pages
            )

        ratios = [size_ratio(t) for t in data.values()]
        ref = result[fmt + "-frames"]
        ref["relative_bytes"] = median(ratios)
        ref["smaller"] = sum(x < 1 for x in ratios)
        ref["relative_cache"] = median(
            t["stored"][fmt] / t["stored"]["col"] for t in data.values()
        )
        for rate in (1, 10, 100):
            relative = {
                ds: cost(trial, fmt, rate) / cost(trial, "col", rate)
                for ds, trial in data.items()
            }
            ref[f"relative_ms_{rate}Mbps"] = dict(
                median=median(relative.values()),
                faster=sum(v < 1 for v in relative.values()),
                by_source=relative,
            )
    return result


if __name__ == "__main__":
    result = summarize(json.loads(Path(sys.argv[1]).read_bytes()))
    if len(sys.argv) > 2:
        result["frames"] = summarize_frames(json.loads(Path(sys.argv[2]).read_bytes()))
    print(
        json.dumps(
            result,
            indent=2,
            allow_nan=False,
        )
    )
