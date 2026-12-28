"""Verify local artifacts before deriving shareable, row-free measurements."""

import hashlib
import json
from collections import Counter
from statistics import median

from . import queries, transport
from .measure import canonical, load, reader, require, suffix
from .samples import CASES, OBSERVED, SEEDS


def audit_wire(root, key, name, expected, stats):
    mid = f"{key}.{name}" + suffix(name)
    proof = f"{key}.{name}.roundtrip.json"
    raw = (root / "intermediates" / mid).read_bytes()
    require(len(raw) == stats["bytes"], mid)
    if "sha256" in stats:
        require(hashlib.sha256(raw).hexdigest() == stats["sha256"], mid)
    require(
        (root / "outputs" / proof).read_bytes()
        == expected
        == canonical(reader(name, raw)),
        proof,
    )
    return mid, proof


def profile(s, n):
    out = {"bytes": s["bytes"]}
    for direction in ("write", "read"):
        times = s[direction + "_ns"]
        require(len(times) == (3 if n >= 1000 else 5) and min(times) > 0, direction)
        out[direction + "_ms"] = median(times) / 1e6
        out[direction + "_drift"] = round(times[-1] / times[0], 5)
        if direction + "_peak" in s:
            out[direction + "_peak"] = s[direction + "_peak"]
        if direction + "_cpu" in s:
            cpu = s[direction + "_cpu"]
            out[direction + "_cpu_ms"] = round(cpu["cpu_ns"] / cpu["calls"] / 1e6, 6)
    out["total_ms"] = out["write_ms"] + out["read_ms"]
    return out


def timing_log(path):
    data = {}
    for line in path.read_bytes().splitlines():
        row = json.loads(line)
        key = row["key"]
        require(key not in data, key)
        data[key] = row["profiles"]
    return data


def summarize_http(timings):
    out = {}
    expected = {
        f"/{key}/{name}/{mode}"
        for key in (*transport.GETS, transport.POST)
        for name in transport.variants(key)
        for mode in (["post"] if key == transport.POST else ["ready", "dynamic"])
    }
    require(expected == timings.keys(), "HTTP matrix")
    for k, rows in timings.items():
        require(len(rows) == 9, k)
        total, server, client = zip(*rows, strict=True)
        app = [s + c for s, c in zip(server, client)]
        out[k] = dict(
            total_ms=median(total) / 1e6,
            server_ms=median(server) / 1e6,
            client_ms=median(client) / 1e6,
            app_ms=median(app) / 1e6,
            residual_ms=median(t - a for t, a in zip(total, app)) / 1e6,
        )
    return out


def audit(root):
    out = root / "outputs"

    def read(name):
        return json.loads((out / (name + ".json")).read_bytes())

    manifest = json.loads((root / "inputs/manifest.json").read_bytes())
    counts = Counter((m["source"], m["kind"]) for m in manifest.values())
    require(
        {p.name for p in (root / "inputs").glob("*.entrada.json")}
        == {k + ".entrada.json" for k in manifest},
        "orphan input",
    )
    for ds, _, _, seed, *_ in CASES:
        require(
            counts[ds, "page"] == 20
            and all(
                counts[ds, k] == 1
                for k in ("post", "object", "envelope", "strata", "sorted")
            ),
            ds,
        )
        for n, draws in ((1, 3), (5, 3), (10, 3), (30, 7), (100, 3), (1000, 1)):
            for i in range(draws):
                m = manifest[f"{ds}-{n}-{i}-page"]
                require((m["n"], m["draw"], m["seed"]) == (n, i, seed + SEEDS[i]), ds)

        def shuffled(kind):
            name = f"{ds}-100-0-{kind}"
            rows, _ = load(root, name, manifest[name])
            return Counter(map(canonical, rows))

        require(
            shuffled("page") == shuffled("sorted"), f"{ds} ordering changed the sample"
        )
    require(
        counts["synthetic", "edge"] == 8 and len(manifest) == 184,
        "incomplete extraction",
    )
    timings = timing_log(out / "timings.jsonl")
    fact = read("factorial")
    meta = read("environment")
    work = read("work")
    qr = read("queries")
    require(
        meta["tcf"] == fact["version"] and meta["python"] == fact["python"],
        "version mismatch",
    )
    require(timings.keys() == manifest.keys(), "incomplete pairs")
    startup = read("startup")
    require(
        startup.keys()
        == {f"/{k}/{c}" for k in transport.GETS[:2] for c in ("json", "tcf")}
        and all(len(v) == 7 for v in startup.values()),
        "startup matrix",
    )
    data = dict(
        environment=meta,
        observed=OBSERVED,
        hubs={},
        cases={},
        factorial={},
        work=work,
        queries={},
        http=summarize_http(read("http")),
        startup={
            k: dict(
                zip(
                    ("total_ms", "import_ms", "first_ms"),
                    (median(t) / 1e6 for t in zip(*v, strict=True)),
                    strict=True,
                )
            )
            for k, v in startup.items()
        },
    )
    index = [
        "# Evidência por caso",
        "",
        "Cada linha passou pela leitura e reconstrução em disco.",
        "",
        "| Caso | Forma | Entrada | Perfil | Arquivo | Reconstrução |",
        "|---|---|---|---|---|---|",
    ]
    mids, proofs = set(), set()
    for key, m in manifest.items():
        rows, expected = load(root, key, m)
        if isinstance(rows, list):
            require(len(rows) == m["n"], key)
        if m["kind"] == "page":
            data["hubs"][m["source"]] = {
                k: m[k]
                for k in (
                    "table",
                    "group",
                    "field",
                    "population",
                    "population_pairs",
                    "hub_sha256",
                )
            }
        entry = {
            k: m[k]
            for k in (
                "source",
                "kind",
                "n",
                "seed",
                "draw",
                "fields",
                "nulls",
                "distinct",
                "pairs",
                "tvd_group",
                "tvd_pair",
            )
            if k in m
        }
        base = {"json", "tcf"}
        if rows and isinstance(rows, list):
            base.update({"quick", "col"})
        stats = timings[key]
        require(stats.keys() == base | {n + "-gz" for n in base}, key)
        checks = [(key, name, s) for name, s in stats.items()]
        first = m["kind"] == "page" and m["draw"] == 0
        if m["kind"] == "edge" or (first and m["n"] == 30):
            f = fact["cases"][key]
            for name in ("json", "tcf"):
                require(f["bytes"][name] == stats[name]["bytes"], key)
            policies = {"tcf", "json"}
            if m["n"]:
                policies.add("noseq")
                checks.append((key + "-noseq", "tcf", {"bytes": f["bytes"]["noseq"]}))
            require(
                f["ns"].keys()
                == {p + "/" + b for p in policies for b in ("py", "native")}
                and all(len(v) == 7 for v in f["ns"].values()),
                key,
            )
            data["factorial"][key] = {
                **f,
                "ns": {k: median(v) for k, v in f["ns"].items()},
            }
        if first and m["n"] in (100, 1000):
            require(key in work, key)
        if first and m["n"] in (1, 30, 100, 1000):
            ops, sel = queries.plan(rows, m)
            answers = canonical({op: ref(rows) for op, (ref, _) in ops.items()})
            require((out / f"{key}.answers.json").read_bytes() == answers, key)
            q = qr[key]
            require(
                q["selectivity"] == sel
                and q["ns"].keys()
                == {
                    f"{op}/{codec}/{state}"
                    for op in ops
                    for codec in ("json", "tcf", "quick")
                    for state in ("fresh", "reuse")
                }
                and all(len(v) == 9 for v in q["ns"].values()),
                key,
            )
            data["queries"][key] = dict(
                selectivity=sel,
                touched=q["touched"],
                ms={k: median(v) / 1e6 for k, v in q["ns"].items()},
            )
        for variant, name, s in checks:
            mid, proof = audit_wire(root, variant, name, expected, s)
            mids.add(mid)
            proofs.add(proof)
            label = name if variant == key else "noseq"
            index.append(
                f"| {key} | {m['kind']} | [entrada](../inputs/{key}.entrada.json) | "
                f"{label} | [corpo](../intermediates/{mid}) | [OK]({proof}) |"
            )
        entry["profiles"] = {name: profile(s, m["n"]) for name, s in stats.items()}
        data["cases"][key] = entry
    require(mids == {p.name for p in (root / "intermediates").iterdir()}, "orphan wire")
    require(
        proofs == {p.name for p in out.glob("*.roundtrip.json")},
        "orphan reconstruction",
    )
    require(
        len(work) == 14 and len(qr) == 28 and len(fact["cases"]) == 15,
        "secondary matrix",
    )
    data["roundtrips"] = len(proofs)
    (out / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf8")
    return data
