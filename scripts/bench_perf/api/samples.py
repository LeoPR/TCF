"""Extract once per hub. Rows stay intact, including nulls and cross-field relationships."""

import hashlib
import json
import random
import string
import sys
from collections import Counter
from pathlib import Path

from ..profiles import compact
from ..shaped_cases import SCENARIOS

# Load the installed TCF via profiles before adding the checkout's auxiliary tools.
sys.path.append(str(Path(__file__).resolve().parents[3] / "src"))
from shaper import ShapeRequest, Shaper  # noqa: E402
from shaper.strategies import ordering, stratify, volume  # noqa: E402
from _paths import interim_db  # noqa: E402

CASES = [
    *SCENARIOS,
    (
        "receita-cnpj",
        "estabelecimentos",
        100,
        823,
        "random",
        "situacao",
        "matriz_filial",
    ),
]
OBSERVED = [ds for ds, *_ in CASES if ds != "tpch-sf001"]
SEEDS = (11, 29, 43, 83, 107, 137, 157)


def draw(population, request):
    """Reuse Shaper's exact final stages on its materialized population."""
    request.assert_valid()
    tables = population.tables
    for stage in (stratify, volume, ordering):
        tables = stage.apply(None, tables, request, [])
    return tables[request.schema[0]]


def tvd(sample, population):
    """Total variation on a subset of population support."""
    n, m = sum(sample.values()), sum(population.values())
    return 1 - sum(min(count / n, population[key] / m) for key, count in sample.items())


def edge_cases(rows):
    """Intentional best/worst candidates, preserving the sample length."""
    rng = random.Random(181)
    letters = string.ascii_letters
    n = len(rows)
    yield "repeat", [dict.fromkeys("abcd", "X" * 32) for _ in rows]
    yield (
        "noise",
        [{k: "".join(rng.choices(letters, k=32)) for k in "abcd"} for _ in rows],
    )
    yield "sequence", [{k: f"order-{k}-{i:024d}-" for k in "abcd"} for i in range(n)]
    runs = [{"value": f"item-{i // 10:03d}"} for i in range(n)]
    yield "runs", runs
    yield "perm", rng.sample(runs, n)
    yield (
        "escape",
        [
            {"v": [None, "", "#TCF1", "\\0", "雪", "*3|x", "^1"][i % 7]}
            for i in range(n)
        ],
    )
    yield "wide", [{f"sensor_{i}": rows[0]["age"] for i in range(100)}]
    yield "empty", []


def extract(root):
    manifest = {}
    inputs = root / "inputs"

    def save(key, obj, **metadata):
        path = inputs / f"{key}.entrada.json"
        path.write_bytes(compact(obj).encode())
        if compact(json.loads(path.read_bytes())) != compact(obj) or key in manifest:
            raise ValueError(key)
        manifest[key] = dict(
            metadata, sha256=hashlib.sha256(path.read_bytes()).hexdigest()
        )

    for ds, table, _, seed, _, group, field in CASES:
        print("Shaper", ds, flush=True)
        db = interim_db(ds)
        if not db.is_file():
            raise FileNotFoundError(db)
        pop = Shaper().apply(ShapeRequest(dataset=ds, schema=[table]))
        data = pop.tables[table]
        pop_groups = Counter(r[group] for r in data)
        pop_pairs = Counter((r[group], r[field]) for r in data)
        with db.open("rb") as fp:
            digest = hashlib.file_digest(fp, "sha256").hexdigest()
        meta = dict(
            source=ds,
            table=table,
            group=group,
            field=field,
            population=len(data),
            hub_sha256=digest,
        )

        def page(n, i, kind="page", pop=pop):
            req = ShapeRequest(
                dataset=ds,
                schema=[table],
                volume=n,
                seed=seed + SEEDS[i],
                order="random",
                stratify_by=group if kind == "strata" else None,
            )
            rows = draw(pop, req)
            if len(rows) != n:
                raise ValueError(req)
            if kind == "sorted":
                rows = sorted(rows, key=lambda r: (r[group] is None, r[group]))
            if kind == "narrow":
                rows = [{k: r[k] for k in (group, field, "age")} for r in rows]
            counts = Counter(r[group] for r in rows)
            pairs = Counter((r[group], r[field]) for r in rows)
            save(
                f"{ds}-{n}-{i}-{kind}",
                rows,
                **meta,
                kind=kind,
                n=n,
                draw=i,
                seed=req.seed,
                fields=len(rows[0]),
                nulls=sum(v is None for r in rows for v in r.values()),
                distinct=[len({r[c] for r in rows}) for c in rows[0]],
                tvd_group=tvd(counts, pop_groups),
                tvd_pair=tvd(pairs, pop_pairs),
                pairs=len(pairs),
                population_pairs=len(pop_pairs),
            )
            return rows

        for n in (1, 5, 10, 30, 100, 1000):
            for i in range(7 if n == 30 else 1 if n == 1000 else 3):
                rows = page(n, i)
                if i == 0 and n == 1:
                    save(f"{ds}-object", rows[0], source=ds, kind="object", n=1)
                    save(
                        f"{ds}-post",
                        {
                            "id": "evt_101",
                            "type": "item.created",
                            "data": {"object": rows[0]},
                        },
                        source=ds,
                        kind="post",
                        n=1,
                    )
                if i == 0 and n == 10:
                    save(
                        f"{ds}-envelope",
                        {
                            "object": "list",
                            "url": "/v1/items",
                            "has_more": True,
                            "data": rows,
                        },
                        source=ds,
                        kind="envelope",
                        n=n,
                    )
        page(100, 0, "strata")
        ordered = page(100, 0, "sorted")
        if ds == "adult-census":
            page(10000, 0, "narrow")
            for label, items in edge_cases(ordered):
                save(
                    f"edge-{label}",
                    items,
                    source="synthetic",
                    kind="edge",
                    n=len(items),
                )
        del page, pop, data
    (inputs / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf8"
    )
    return manifest
