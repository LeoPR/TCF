"""# Projeções com quadros Zstandard independentes

Controle exploratório adicional do ensaio A. Manter as seis tabelas,
as três projeções por tabela e os dois lados da comparação. Reutilizar
as colunas de um snapshot confiável e comparar remontar e comprimir
com copiar quadros já comprimidos. Nível 3, 15 blocos sorteados após
aquecimento. Os dois caminhos usam a mesma leitura de fluxo. Incluir
pontuação JSON e cabeçalho TCF. Pagar o preparo inicial do formato
separadamente. Medir memória em bytes de conteúdo, excluindo objetos Python.
Exigir identidade com a projeção sem Zstandard e leitura de todas as colunas.
"""

import argparse
import json
from functools import partial
from pathlib import Path

from . import measure as m
from .reuse import MAGIC_RECORDS_B, Proof, assemble, fragments, matched, project
from .reuse_report import summarize_frames


class Stream:
    def __init__(self, zstd):
        self.reader = zstd.ZstdDecompressor()

    def decompress(self, raw):
        with self.reader.stream_reader(raw, read_across_frames=True) as reader:
            return reader.read()


def prepare(fmt, blocks, compress):
    if fmt == "col":
        syntax = tuple(compress(x) for x in (b"{", b",", b"}"))
        return syntax, {k: compress(head + body) for k, (head, body) in blocks.items()}
    return (), {k: compress(body) for k, (_, body) in blocks.items()}


def send(fmt, blocks, compress, cache, fields):
    if cache is None:
        return compress(assemble(fmt, blocks, fields))
    syntax, frames = cache
    if fmt == "col":
        start, comma, end = syntax
        return start + comma.join(frames[k] for k in fields) + end
    header = MAGIC_RECORDS_B + b",".join(blocks[k][0] for k in fields) + b"\n"
    return compress(header) + b"".join(frames[k] for k in fields)


def run(proof, root, zstd):
    src = json.loads((root / "outputs/evidence.json").read_bytes())
    hashes = json.loads((root / "outputs/hashes.json").read_bytes())
    enc = zstd.ZstdCompressor(level=3)
    dec = Stream(zstd)
    data = {}
    for ds, source in src["sources"].items():
        key = "A-" + ds
        raw = (root / "inputs" / (key + ".entrada.json")).read_bytes()
        rows = json.loads(raw)
        expected = proof.source(key, rows)
        m.check_wire(expected, raw)
        m.require(
            proof.files[f"inputs/{key}.entrada.json"]
            == hashes[f"inputs/{key}.entrada.json"],
            key,
        )
        cache = {}
        meta = {}
        setup = {}
        for fmt in ("col", "quick", "tcf"):
            f = f"intermediates/{key}.{fmt}" + m.suffix(fmt)
            body = proof.check(key, fmt, fmt, (root / f).read_bytes(), expected)
            m.require(proof.files[f] == hashes[f], f)
            blocks = fragments(fmt, body)
            builder = partial(prepare, fmt, blocks, enc.compress)
            syntax, frames = builder()
            cache[fmt] = blocks, (syntax, frames)
            size = sum(map(len, syntax)) + sum(map(len, frames.values()))
            if fmt != "col":
                size += sum(len(h) for h, _ in blocks.values())
            meta[fmt] = size
            setup[fmt] = builder, cache[fmt][1]
        costs = matched(setup, 15, key + "-frames")
        jobs = []
        for i, entry in enumerate(source["dashboard"]["projections"]):
            fields = entry["fields"]
            target = key + "-" + str(i)
            subset = project(rows, fields)
            original = proof.source(target, subset)
            m.require(
                proof.files[f"inputs/{target}.entrada.json"]
                == hashes[f"inputs/{target}.entrada.json"],
                target,
            )
            tasks = {}
            sizes = {}
            for fmt, (blocks, ready) in cache.items():
                for opt in (False, True):
                    name = fmt + ("-frames" if opt else "")
                    call = partial(
                        send, fmt, blocks, enc.compress, ready if opt else None, fields
                    )
                    wire = proof.check(target, name, fmt, call(), original, dec)
                    m.check_wire(assemble(fmt, blocks, fields), dec.decompress(wire))
                    sizes[name] = len(wire)
                    tasks[name + "/write"] = call, wire

                    def read(fmt=fmt, wire=wire):
                        return m.reader(fmt, dec.decompress(wire))

                    tasks[name + "/read"] = read, subset
            jobs.append(dict(bytes=sizes, ns=matched(tasks, 15, target + "-frames")))
        data[ds] = dict(stored=meta, setup_ns=costs, projections=jobs)
    proof.save("datasets-provenance.md", (root / "datasets-provenance.md").read_bytes())
    proof.save(
        "outputs/frames.json", json.dumps(data, separators=(",", ":")).encode() + b"\n"
    )
    proof.save(
        "outputs/summary.json", json.dumps(summarize_frames(data), indent=2).encode()
    )
    proof.save(
        "result.md",
        b"# Quadros por coluna\n\n[Resultados](outputs/summary.json) e [provas](outputs/INDEX.md).\n",
    )
    proof.finish()


if __name__ == "__main__":
    import zstandard as zstd

    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(Proof(args.out, __doc__.encode()), args.source, zstd)
