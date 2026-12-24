"""Compare complete record batches. Run python -m scripts.bench_perf.profiles."""

import argparse
import json
import math
import platform
import random
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import tcf
from tcf.wire import MAGIC_RECORDS
from tcf.multi.core import _esc_name
from tcf.composicional.syntax import M8AVirtualRefsSyntax


def columns(rows):
    if not rows or type(rows[0]) is not dict or not rows[0]:
        raise ValueError("esperava registros retangulares")
    keys = tuple(rows[0])
    if any(type(r) is not dict or tuple(r) != keys for r in rows):
        raise ValueError("chaves ou ordem divergentes")
    return {k: [r[k] for r in rows] for k in keys}


def utf8len(s):
    return len(s) if s.isascii() else len(s.encode())


def literal(s):
    if s is None:
        return "0"
    text = M8AVirtualRefsSyntax._escape_lit(s)[0]
    return "\\" + text if text.startswith("^") else text


def runs(vs):
    # Não constrói lista de grupos nem tabela de únicos.
    last, n = vs[0], 0
    for v in vs:
        if v == last:
            n += 1
        else:
            yield last, n
            last, n = v, 1
    yield last, n


def rle(vs):
    out = []
    for val, count in runs(vs):
        unit = literal(val) + "\n"
        if count == 1:
            out.append(unit)
        else:
            prefix = f"*{count}|"
            if len(prefix) < (count - 1) * utf8len(unit):
                out.append(prefix + unit)
            else:
                out.append(unit * count)
    return "".join(out)


def typed(vs):
    types = set(map(type, vs)) - {type(None)}
    if types <= {str}:
        return vs, ""
    if types == {bool}:
        return [None if v is None else "true" if v else "false" for v in vs], "B"
    if types <= {int, float}:
        if float in types and any(
            type(v) is float and not math.isfinite(v) for v in vs
        ):
            raise ValueError("número fora do domínio JSON")
        return [None if v is None else str(v) for v in vs], "N"
    raise ValueError("coluna mista ou aninhada")


def quick(data):
    """Experimental rectangular records only. Skip OBAT and dictionary search."""
    table = columns(data)
    meta, bodies = [], []
    n = len(data)
    for name, vs in table.items():
        if type(name) is not str or "\n" in name or "\r" in name:
            raise ValueError("invalid name")
        tag = ""
        try:
            raw = "\n".join(vs)
        except TypeError:
            vs, tag = typed(vs)
            raw = None if None in vs else "\n".join(vs)
        if raw is not None:
            if "\r" in raw or raw.count("\n") != n - 1:
                raise ValueError("multiline field")
        elif any(v is not None and ("\r" in v or "\n" in v) for v in vs):
            raise ValueError("multiline field")
        if raw is None:
            mode, body = "", rle(vs)
        else:
            mode, body = "!", raw
            if n >= 8 and vs[0] == vs[1] == vs[2] == vs[3]:
                candidate = rle(vs)
                if utf8len(candidate) < utf8len(raw):
                    mode, body = "", candidate
        size = (
            ""
            if len(meta) + 1 == len(table) and not tag
            else f"{utf8len(body):x}{tag}="
        )
        meta.append(mode + size + _esc_name(name))
        bodies.append(body)
    return "".join([MAGIC_RECORDS, ",".join(meta), "\n", *bodies])


def compact(rows):
    return json.dumps(rows, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


PROFILES = {
    "json": (compact, json.loads),
    "quick": (quick, tcf.decode),
    "tcf": (tcf.encode, tcf.decode),
}


def measure(root, key, rows, repeats):
    source = root / "inputs" / f"{key}.json"
    source.write_bytes(compact(rows).encode())
    result = {}
    jobs = []
    for name, (encode, decode) in PROFILES.items():
        ext = "json" if name == "json" else "tcf"
        path = root / "intermediates" / f"{key}.{name}.{ext}"
        check = root / "outputs" / f"{key}.{name}.roundtrip.json"
        path.write_bytes(encode(rows).encode())
        blob = path.read_bytes().decode()
        check.write_bytes(compact(decode(blob)).encode())
        if check.read_bytes() != source.read_bytes():
            raise ValueError(f"round-trip failed for {key} / {name}")
        result[name] = dict(
            bytes=path.stat().st_size, sha256=sha256(path.read_bytes()).hexdigest()
        )
        jobs.extend([(name, "write", encode, rows), (name, "read", decode, blob)])
    rng = random.Random(41)
    for _ in range(repeats):
        rng.shuffle(jobs)
        for name, kind, func, data in jobs:
            start = perf_counter_ns()
            value = func(data)
            elapsed = perf_counter_ns() - start
            del value
            result[name].setdefault(kind + "_ns", []).append(elapsed)
    for stats in result.values():
        for kind in ("read", "write"):
            stats[kind + "_ms"] = median(stats[kind + "_ns"]) / 1e6
    return result


def column_json_size(root, key, rows):
    """Control for the cost of repeating field names. Size only, outside timings."""
    path = root / "intermediates" / f"{key}.columns.json"
    path.write_bytes(compact(columns(rows)).encode())
    table = json.loads(path.read_bytes())
    restored = [dict(zip(table, row)) for row in zip(*table.values(), strict=True)]
    check = root / "outputs" / f"{key}.columns.roundtrip.json"
    check.write_bytes(compact(restored).encode())
    if check.read_bytes() != (root / "inputs" / f"{key}.json").read_bytes():
        raise ValueError(f"column JSON round-trip failed for {key}")
    return path.stat().st_size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, required=True, help="new private run directory"
    )
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--sizes", type=int, nargs="+", default=[100, 1000])
    args = parser.parse_args()
    if (
        min(args.sizes) < 1
        or args.repeats < 1
        or len(set(args.sizes)) != len(args.sizes)
    ):
        parser.error("use distinct positive sizes and positive repeats")
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
    from shaper import Shaper, ShapeRequest
    from .shaped_cases import SCENARIOS

    root = args.out
    root.mkdir(parents=True, exist_ok=False)
    for stage in ("inputs", "intermediates", "outputs"):
        (root / stage).mkdir()
    results = dict(
        python=platform.python_version(),
        platform=platform.platform(),
        tcf=tcf.__version__,
        accelerator=M8AVirtualRefsSyntax._detect_compositions_accelerated,
        cases={},
    )
    index = ["# Paired record samples", ""]
    for ds, table, _, seed, order, group, field in SCENARIOS:
        for size in args.sizes:
            key = f"{ds}-{size}"
            sample = Shaper().apply(
                ShapeRequest(
                    dataset=ds,
                    schema=[table],
                    volume=size,
                    order=order,
                    seed=seed,
                    stratify_by=group,
                )
            )
            rows = sample.tables[table]
            if len(rows) != size:
                raise ValueError(key)
            stats = measure(root, key, rows, args.repeats)
            results["cases"][key] = dict(
                table=table,
                seed=seed,
                order=order,
                group=group,
                field=field,
                pairs=len({(r[group], r[field]) for r in rows}),
                rows=size,
                columns=len(rows[0]),
                column_json_bytes=column_json_size(root, key, rows),
                profiles=stats,
            )
            for name in (*stats, "columns"):
                index.append(
                    f"- [{key}](../inputs/{key}.json) · {name} · [OK]({key}.{name}.roundtrip.json)"
                )
            print(key, {k: v["bytes"] for k, v in stats.items()}, flush=True)
    (root / "outputs" / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf8")
    (root / "outputs" / "results.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    main()
