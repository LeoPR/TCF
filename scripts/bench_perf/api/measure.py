"""Paired, serial operations. No disk, instrumentation or oracle in timed intervals."""

import gzip
import hashlib
import json
import random
import time
import tracemalloc
from functools import partial

import tcf

from ..profiles import columns, compact, quick


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(data):
    return compact(data).encode("utf-8")


def column_read(raw):
    data = json.loads(raw)
    return [dict(zip(data, row)) for row in zip(*data.values(), strict=True)]


def writer(name, rows):
    if name.endswith("-gz"):
        return gzip.compress(writer(name[:-3], rows), compresslevel=6, mtime=0)
    if name == "json":
        return canonical(rows)
    if name == "col":
        return canonical(columns(rows))
    if name == "quick":
        return quick(rows).encode()
    if name == "tcf":
        return tcf.encode(rows).encode()
    raise ValueError(name)


def reader(name, raw):
    if name.endswith("-gz"):
        return reader(name[:-3], gzip.decompress(raw))
    if name == "json":
        return json.loads(raw)
    if name == "col":
        return column_read(raw)
    if name in ("tcf", "quick"):
        return tcf.decode(raw.decode())
    raise ValueError(name)


def suffix(name):
    return (".json" if name.startswith(("json", "col")) else ".tcf") + (
        ".gz" if name.endswith("-gz") else ""
    )


def load(root, key, meta):
    raw = (root / "inputs" / f"{key}.entrada.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == meta["sha256"], key)
    rows = json.loads(raw)
    require(canonical(rows) == raw, key)
    return rows, raw


def validate(root, key, name, raw, expected):
    """Only release measurements after reconstructing from the persisted wire."""
    mid = root / "intermediates"
    path = mid / (f"{key}.{name}" + suffix(name))
    path.write_bytes(raw)
    saved = path.read_bytes()
    require(saved == raw, key)
    recovered = reader(name, saved)
    proof = root / "outputs" / f"{key}.{name}.roundtrip.json"
    proof.write_bytes(canonical(recovered))
    require(proof.read_bytes() == expected, f"{key} {name} round-trip")
    return saved


def measure_jobs(tasks, repeats, seed):
    """Each task returns an object retained until after the clock stops."""
    rng = random.Random(seed)
    order = list(tasks)
    times = {label: [] for label in order}
    for _ in range(repeats):
        rng.shuffle(order)
        for label in order:
            call, check = tasks[label]
            t0 = time.perf_counter_ns()
            value = call()
            elapsed = time.perf_counter_ns() - t0
            check(value)
            times[label].append(elapsed)
            del value
    return times


def peak(call):
    tracemalloc.start()
    try:
        _value = call()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def cpu_block(call):
    """Aggregate process time over at least 250 ms to reduce Windows tick error."""
    elapsed = time.perf_counter_ns()
    start = time.process_time_ns()
    n = 0
    while time.perf_counter_ns() - elapsed < 250_000_000:
        call()
        n += 1
    return {"calls": n, "cpu_ns": time.process_time_ns() - start}


def check_wire(expected, actual):
    require(actual == expected, "non-deterministic wire")


def check_rows(expected, actual):
    require(canonical(actual) == expected, "content, order or type changed")


def bench_case(root, key, meta):
    rows, original = load(root, key, meta)
    base = ["json", "tcf"]
    if isinstance(rows, list) and rows:
        base += ["col", "quick"]
    stats = {}
    tasks = {}
    for name in base + [p + "-gz" for p in base]:
        write = partial(writer, name, rows)
        raw = validate(root, key, name, write(), original)
        read = partial(reader, name, raw)
        stats[name] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        tasks[name + "/write"] = write, partial(check_wire, raw)
        tasks[name + "/read"] = read, partial(check_rows, original)
    times = measure_jobs(tasks, 3 if meta["n"] >= 1000 else 5, key)
    for task, samples in times.items():
        name, direction = task.split("/")
        stats[name][direction + "_ns"] = samples
    if meta["kind"] == "page" and meta["n"] in (30, 1000) and meta["draw"] == 0:
        for name in base:
            for direction in ("write", "read"):
                call = tasks[f"{name}/{direction}"][0]
                stats[name][direction + "_peak"] = peak(call)
                if meta["n"] == 30:
                    stats[name][direction + "_cpu"] = cpu_block(call)
    check_rows(original, rows)
    return stats


def run(root, manifest):
    target = root / "outputs" / "timings.jsonl"
    keys = sorted(manifest)
    random.Random(6397).shuffle(keys)
    with target.open("x", encoding="utf8") as log:
        for i, key in enumerate(keys):
            meta = manifest[key]
            if i % 15 == 0 or meta["n"] >= 1000:
                print("measure", i, key, flush=True)
            stats = bench_case(root, key, meta)
            log.write(compact(dict(key=key, profiles=stats)) + "\n")
            log.flush()
