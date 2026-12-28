"""Run with the accelerated checkout in a separate process, never during another benchmark."""

import json
import platform
import random
import sys
from collections import Counter
from contextlib import ExitStack
from functools import partial
from pathlib import Path
from time import perf_counter_ns
from unittest.mock import patch

import tcf
from tcf.core import online
from tcf.composicional import syntax
from tcf.composicional.syntax import M8AVirtualRefsSyntax as HCC

from ..layers import perfil_de
from . import BASELINE_VERSIONS
from .measure import canonical, check_wire, load, require, validate

NATIVE = HCC._detect_compositions
PYTHON = HCC._detect_compositions_py


def encode(data, seq):
    if seq:
        return tcf.encode(data)
    return tcf.encode(data, layers=tcf.PipelineConfig(hcc_seq_rle=False))


def trace(root, key, rows, original):
    calls = Counter()

    class WindowCounter(Counter):
        def __setitem__(self, key, value):
            calls["windows"] += 1
            calls["window_items"] += len(key)
            calls["repeated"] += int(value > 1)
            return super().__setitem__(key, value)

    class Buckets:
        def __init__(self, index):
            self.index = index

        def get(self, key):
            bucket = self.index.get(key)
            if not bucket:
                return bucket
            calls["available"] += len(bucket)
            return self.visits(bucket)

        def visits(self, bucket):
            for i in bucket:
                calls["visited"] += 1
                yield i

    def observe(fn):
        def traced_search(s, ls, strings, lens, index, limit, minimum):
            return fn(s, ls, strings, lens, Buckets(index), limit, minimum)

        return traced_search

    def traced(self, lines, atoms):
        calls["detector"] += 1
        calls["lines"] += len(lines)
        calls["atoms"] += atoms
        calls["pieces"] += sum(len(line) for line in lines if line)
        return PYTHON(self, lines, atoms)

    with (
        patch.object(HCC, "_detect_compositions", traced),
        patch.object(syntax, "Counter", WindowCounter),
        patch.object(online, "_melhor_pref", observe(online._melhor_pref)),
        patch.object(online, "_melhor_suf", observe(online._melhor_suf)),
    ):
        text, layers = perfil_de(partial(tcf.encode, rows), gate_bytes=False)
    wire = (root / "intermediates" / f"{key}.tcf.tcf").read_bytes()
    check_wire(wire, text.encode())
    require(canonical(tcf.decode(text)) == original, key)
    for bucket in ("prepass", "obat", "hcc"):
        calls[bucket] = layers.get(bucket, {}).get("n_calls", 0)

    return calls, wire


def volumes(root, manifest):
    """Post hoc operation counts on the same draws. No times from the wrappers."""
    work = {}
    for key, m in manifest.items():
        if m["kind"] == "page" and m["draw"] == 0 and m["n"] in (100, 1000):
            rows, original = load(root, key, m)
            work[key] = trace(root, key, rows, original)[0]
    (root / "outputs" / "work.json").write_bytes(canonical(work))


def run(root, manifest):
    require(
        tcf.__version__ in BASELINE_VERSIONS and HCC._detect_compositions_accelerated,
        "Cython build of the same baseline required",
    )
    require(json.encoder.c_make_encoder is not None, "_json required")
    results = {}
    for key, m in manifest.items():
        if not (
            (m["kind"] == "page" and m["n"] == 30 and m["draw"] == 0)
            or m["kind"] == "edge"
        ):
            continue
        rows, original = load(root, key, m)
        calls, wire = trace(root, key, rows, original)
        expected = {"tcf": wire, "json": original}
        # The empty list has no flat string columns to configure.
        if m["n"]:
            expected["noseq"] = validate(
                root, key + "-noseq", "tcf", encode(rows, False).encode(), original
            )
        tasks = {
            f"{policy}/{backend}": []
            for policy in expected
            for backend in ("py", "native")
        }
        rng = random.Random("factor-" + key)
        order = list(tasks)
        for i in range(8):
            rng.shuffle(order)
            for label in order:
                policy, backend = label.split("/")
                with ExitStack() as ctx:
                    if policy == "json":
                        if backend == "py":
                            ctx.enter_context(
                                patch.object(json.encoder, "c_make_encoder", None)
                            )
                            ctx.enter_context(
                                patch.object(
                                    json.encoder,
                                    "encode_basestring",
                                    json.encoder.py_encode_basestring,
                                )
                            )
                        op = partial(canonical, rows)
                    else:
                        ctx.enter_context(
                            patch.object(
                                HCC,
                                "_detect_compositions",
                                PYTHON if backend == "py" else NATIVE,
                            )
                        )
                        # Keep the option object out of the timed interval.
                        kw = (
                            {}
                            if policy == "tcf"
                            else {"layers": tcf.PipelineConfig(hcc_seq_rle=False)}
                        )

                        def op(kw=kw):
                            return tcf.encode(rows, **kw).encode()

                    start = perf_counter_ns()
                    raw = op()
                    elapsed = perf_counter_ns() - start
                    check_wire(expected[policy], raw)
                    if i:
                        tasks[label].append(elapsed)
        require(HCC._detect_compositions is NATIVE, key)
        results[key] = dict(
            ns=tasks, calls=calls, bytes={k: len(v) for k, v in expected.items()}
        )
    (root / "outputs" / "factorial.json").write_bytes(
        canonical(
            dict(
                version=tcf.__version__, python=platform.python_version(), cases=results
            )
        )
    )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    manifest = json.loads((root / "inputs/manifest.json").read_bytes())
    run(root, manifest)
    volumes(root, manifest)
