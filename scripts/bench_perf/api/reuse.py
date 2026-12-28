"""Prepared column fragments, complete bodies and independent messages. See REUSE.md."""

import argparse
import hashlib
import json
import platform
import random
from collections import Counter
from functools import partial
from pathlib import Path
from time import perf_counter_ns

import tcf
from tcf.composicional.syntax import M8AVirtualRefsSyntax as HCC
from tcf.multi.core import _esc_name, _parse_meta
from tcf.wire import MAGIC_RECORDS_B

from ..profiles import columns
from . import measure as m
from . import BASELINE_VERSIONS, samples
from .reuse_report import summarize

FORMATS = ("json", "col", "quick", "tcf")


def fragments(fmt, raw):
    """Split only trusted, locally encoded independent columns with explicit names."""
    if fmt == "col":
        return {
            k: (m.canonical(k) + b":", m.canonical(v))
            for k, v in json.loads(raw).items()
        }
    header, lf, body = raw.partition(b"\n")
    m.require(lf and header.startswith(MAGIC_RECORDS_B), "expected flat records")
    parts = _parse_meta(header[len(MAGIC_RECORDS_B) :].decode())
    start = 0
    blocks = {}
    for size, name, mode, nature, tag in parts:
        m.require(
            name is not None and name not in blocks and nature is None,
            "unsupported column",
        )
        stop = len(body) if size is None else start + size
        m.require(stop <= len(body), "truncated column")
        prefix = {"raw": "!", "dict": "@", "split": "%", "tcf": ""}[mode]
        token = f"{prefix}{stop - start:x}{(tag or '').upper()}={_esc_name(name)}"
        blocks[name] = (token.encode(), body[start:stop])
        start = stop
    m.require(start == len(body), "trailing data")
    return blocks


def assemble(fmt, blocks, fields):
    if fmt == "col":
        return b"{" + b",".join(b"".join(blocks[k]) for k in fields) + b"}"
    heads, bodies = zip(*(blocks[k] for k in fields))
    return MAGIC_RECORDS_B + b",".join(heads) + b"\n" + b"".join(bodies)


def project(rows, fields):
    return [{k: r[k] for k in fields} for r in rows]


def group(fmt, raw, key):
    if fmt == "json":
        return dict(Counter(r[key] for r in json.loads(raw)))
    if fmt == "col":
        return dict(Counter(json.loads(raw)[key]))
    return tcf.view(raw.decode()).group_count(key)


def timed(call):
    start = perf_counter_ns()
    value = call()
    return value, perf_counter_ns() - start


class Proof:
    """Build a fresh private run. No samples, decoded answers or dictionaries in git."""

    def __init__(self, root, protocol=None):
        self.root = root
        root.mkdir(parents=True, exist_ok=False)
        for folder in ("inputs", "intermediates", "outputs"):
            (root / folder).mkdir()
        self.files = {}
        self.save(
            "README.md", protocol or Path(__file__).with_name("REUSE.md").read_bytes()
        )
        self.links = []

    def save(self, file, raw):
        m.require(file not in self.files, file)
        path = self.root / file
        path.write_bytes(raw)
        saved = path.read_bytes()
        m.check_wire(raw, saved)
        self.files[file] = hashlib.sha256(saved).hexdigest()
        return saved

    def source(self, key, rows):
        return self.save(f"inputs/{key}.entrada.json", m.canonical(rows))

    def check(self, key, label, fmt, raw, expected, dec=None):
        ext = m.suffix(fmt) + (".zst" if dec else "")
        file = f"intermediates/{key}.{label}{ext}"
        saved = self.save(file, raw)
        decoded = dec.decompress(saved) if dec else saved
        answer = m.canonical(m.reader(fmt, decoded))
        proof = f"outputs/{key}.{label}.roundtrip.json"
        m.require(self.save(proof, answer) == expected, proof)
        self.links.append(
            f"| [{key}](../inputs/{key}.entrada.json) | {label} | [cópia](../{file}) | [OK](../{proof}) |"
        )
        return saved

    def finish(self):
        m.require(self.links, "missing evidence")
        self.save(
            "run.py",
            b'"""Recheck from repository root."""\nfrom pathlib import Path\nimport hashlib,json\nroot=Path(__file__).parent\nfor k,v in json.loads((root/"outputs/hashes.json").read_bytes()).items():\n    if hashlib.sha256((root/k).read_bytes()).hexdigest()!=v: raise ValueError(k)\n',
        )
        for file, digest in self.files.items():
            m.require(
                hashlib.sha256((self.root / file).read_bytes()).hexdigest() == digest,
                file,
            )
        self.save("outputs/hashes.json", m.canonical(self.files))
        self.save(
            "outputs/INDEX.md",
            (
                "\n".join(
                    [
                        "# Reconstruções validadas",
                        "",
                        "Ver [protocolo](../README.md). Cada corpo reconstrói a entrada correspondente.",
                        "",
                        "| Entrada | Perfil | Corpo | Recuperação |",
                        "|---|---|---|---|",
                        *self.links,
                        "",
                    ]
                )
            ).encode(),
        )


def matched(tasks, repeat, seed):
    jobs = {}
    for name, (fn, expected) in tasks.items():
        check = (
            partial(m.check_wire, expected)
            if isinstance(expected, (bytes, dict, tuple))
            else partial(m.check_rows, m.canonical(expected))
        )
        check(fn())
        jobs[name] = fn, check
    return m.measure_jobs(jobs, repeat, seed)


def add_body(proof, key, variant, fmt, build, expected, rows, tasks, enc, dec):
    """Charge transport compression on every assembly. Cached response only pays read."""
    stats = {}
    for z in (False, True):
        label = variant + ("-z" if z else "")
        write = (lambda: enc.compress(build())) if z else build
        raw = proof.check(key, label, fmt, write(), expected, dec if z else None)
        tasks[label + "/write"] = write, raw
        tasks[label + "/read"] = (
            (lambda raw=raw, z=z: m.reader(fmt, dec.decompress(raw) if z else raw)),
            rows,
        )
        stats[label] = len(raw)
    return stats


def dashboard(proof, ds, rows, group_key, other, zstd):
    enc = zstd.ZstdCompressor(level=3)
    dec = zstd.ZstdDecompressor()
    key = "A-" + ds
    expected = proof.source(key, rows)
    oracle = dict(Counter(r[group_key] for r in rows))
    answer = [[k, v] for k, v in oracle.items()]
    answer_raw = proof.source(key + "-agg", answer)
    tasks = {}
    cache = {}
    sizes = {}
    stored = {}
    prep = {}

    # Same fields and full snapshot for every fragment cache. No row reconstruction
    # in the JSON-columnar preparation path.
    def prepare(fmt):
        if fmt == "col":
            return {
                k: (m.canonical(k) + b":", m.canonical(v))
                for k, v in columns(rows).items()
            }
        return fragments(fmt, m.writer(fmt, rows))

    for fmt in FORMATS:
        full = m.writer(fmt, rows)
        if fmt != "json":
            cache[fmt] = prepare(fmt)
            stored[fmt] = sum(len(a) + len(b) for a, b in cache[fmt].values())
            proof.check(
                key,
                fmt + "-rebuilt",
                fmt,
                assemble(fmt, cache[fmt], tuple(rows[0])),
                expected,
            )
            prep[fmt] = partial(prepare, fmt), cache[fmt]
        for z in (False, True):
            label = fmt + ("-z" if z else "")
            raw = proof.check(
                key,
                label,
                fmt,
                enc.compress(full) if z else full,
                expected,
                dec if z else None,
            )

            def read_group(fmt=fmt, raw=raw, z=z):
                return group(fmt, dec.decompress(raw) if z else raw, group_key)

            sizes[label] = len(raw)
            tasks[label] = read_group, oracle
    for z in (False, True):
        label = "answer" + ("-z" if z else "")
        raw = proof.check(
            key + "-agg",
            label,
            "json",
            enc.compress(answer_raw) if z else answer_raw,
            answer_raw,
            dec if z else None,
        )
        sizes[label] = len(raw)
        tasks[label] = (
            (lambda raw=raw, z=z: dict(json.loads(dec.decompress(raw) if z else raw))),
            oracle,
        )
    result = dict(
        group_bytes=sizes,
        group_ns=matched(tasks, 5, key),
        setup_ns=matched(prep, 5, key + "-setup"),
        stored=stored,
        projections=[],
    )
    third = next(k for k in rows[0] if k not in (group_key, other))
    for i, fields in enumerate(
        ((group_key, other), (other, third), (third, group_key))
    ):
        subset = project(rows, fields)
        target = f"{key}-{i}"
        source = proof.source(target, subset)
        tasks = {}
        sizes = {}
        for fmt in FORMATS:

            def direct(fmt=fmt):
                return m.writer(fmt, project(rows, fields))

            sizes.update(
                add_body(
                    proof, target, fmt, fmt, direct, source, subset, tasks, enc, dec
                )
            )
            if fmt != "json":
                copy = partial(assemble, fmt, cache[fmt], fields)
                sizes.update(
                    add_body(
                        proof,
                        target,
                        fmt + "-copy",
                        fmt,
                        copy,
                        source,
                        subset,
                        tasks,
                        enc,
                        dec,
                    )
                )
        result["projections"].append(
            dict(fields=fields, bytes=sizes, ns=matched(tasks, 5, target))
        )
    return result


def context(proof, ds, rows, zstd):
    """Train only on disjoint positions, then freeze the table for the whole test."""
    train = {fmt: [] for fmt in FORMATS}
    pages = [rows[i : i + 20] for i in range(0, 1920, 20)]
    m.require(len(rows) == 1920, "sample length")
    for i, train_page in enumerate(pages[:64]):
        key = f"B-{ds}-train{i}"
        expected = proof.source(key, train_page)
        for fmt in FORMATS:
            train[fmt].append(
                proof.check(key, fmt, fmt, m.writer(fmt, train_page), expected)
            )

    codecs = {}
    table = {}
    for fmt in FORMATS:
        d, dt = timed(lambda: zstd.train_dictionary(4096, train[fmt], threads=0))
        raw = proof.save(f"intermediates/B-{ds}-{fmt}.zdict", d.as_bytes())
        frozen = zstd.ZstdCompressionDict(raw)
        _, prep = timed(lambda: frozen.precompute_compress(level=3))
        table[fmt] = dict(bytes=len(raw), train_ns=dt, prepare_ns=prep)
        for shared in (False, True):
            enc = zstd.ZstdCompressor(level=3, dict_data=frozen if shared else None)
            dec = zstd.ZstdDecompressor(
                dict_data=zstd.ZstdCompressionDict(raw) if shared else None
            )
            codecs[fmt, shared] = enc, dec

    observations = []
    for i, items in enumerate(pages[64:]):
        key = f"B-{ds}-test{i}"
        expected = proof.source(key, items)
        tasks = {}
        sizes = {}
        for fmt in FORMATS:
            for shared in (False, True):
                label = fmt + ("-dict" if shared else "")
                enc, dec = codecs[fmt, shared]

                def write(enc=enc, fmt=fmt):
                    return enc.compress(m.writer(fmt, items))

                raw = proof.check(key, label, fmt, write(), expected, dec)
                if shared:
                    m.require(zstd.get_frame_parameters(raw).dict_id != 0, label)
                    try:
                        codecs[fmt, False][1].decompress(raw)
                    except zstd.ZstdError:
                        pass
                    else:
                        raise ValueError("context unexpectedly optional")
                sizes[label] = len(raw)
                tasks[label + "/write"] = write, raw
                tasks[label + "/read"] = (
                    (
                        lambda dec=dec, raw=raw, fmt=fmt: m.reader(
                            fmt, dec.decompress(raw)
                        )
                    ),
                    items,
                )
        observations.append(dict(bytes=sizes, ns=matched(tasks, 3, key)))
    return dict(dictionaries=table, pages=observations)


def main():
    import zstandard as zstd

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    m.require(tcf.__version__ in BASELINE_VERSIONS, "requires the baseline codec")
    manifest = json.loads((args.panel / "inputs/manifest.json").read_bytes())
    proof = Proof(args.out)
    data = dict(
        environment=dict(
            tcf=tcf.__version__,
            python=platform.python_version(),
            accelerated=bool(HCC._detect_compositions_accelerated),
            zstandard=zstd.__version__,
            libzstd=zstd.ZSTD_VERSION,
            system=platform.platform(),
            plan_sha256=proof.files["README.md"],
        ),
        sources={},
    )
    order = [case for case in samples.CASES if case[0] in samples.OBSERVED]
    random.Random(245).shuffle(order)
    provenance = [
        "# Fontes",
        "",
        "A usa as páginas de 1.000 do Shaper no painel. B usa o mesmo hub com outro sorteio.",
        "",
    ]
    for ds, table, _, seed, _, group_key, other in order:
        print(ds, "A", flush=True)
        key = ds + "-1000-0-page"
        meta = manifest[key]
        rows, _ = m.load(args.panel, key, meta)
        with samples.interim_db(ds).open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        m.require(digest == meta["hub_sha256"] and len(rows) == 1000, ds)
        panel = dashboard(proof, ds, rows, group_key, other, zstd)
        print(ds, "B", flush=True)
        request = samples.ShapeRequest(
            dataset=ds, schema=[table], seed=seed + 2700, volume=1920, order="random"
        )
        batch = samples.Shaper().apply(request).tables[table]
        service = context(proof, ds, batch, zstd)
        data["sources"][ds] = dict(
            sha256=digest,
            table=table,
            seed_a=meta["seed"],
            seed_b=request.seed,
            dashboard=panel,
            context=service,
        )
        provenance.append(
            f"- {ds} · {table} · {digest} · A {meta['seed']} · B {request.seed}"
        )
        proof.save(f"outputs/{ds}.json", m.canonical(data["sources"][ds]))
    proof.save("datasets-provenance.md", ("\n".join(provenance) + "\n").encode())
    data["reconstructions"] = len(proof.links)
    stats = summarize(data)
    proof.save(
        "outputs/summary.json", json.dumps(stats, indent=2, allow_nan=False).encode()
    )
    proof.save(
        "outputs/evidence.json",
        json.dumps(data, allow_nan=False, separators=(",", ":"))
        .replace('},{"bytes":', '},\n{"bytes":')
        .encode()
        + b"\n",
    )
    proof.save(
        "result.md",
        f"# Reutilização\n\n{len(proof.links)} provas em [disco](outputs/INDEX.md). [Resultados](outputs/summary.json).\n".encode(),
    )
    proof.finish()
    print(data["reconstructions"], "OK")


if __name__ == "__main__":
    main()
