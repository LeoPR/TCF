"""Run from the repo root using the pure wheel with PYTHONHASHSEED=0."""

import argparse
import gc
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import zlib
from pathlib import Path

import tcf
from tcf.composicional.syntax import M8AVirtualRefsSyntax as HCC

from . import BASELINE_VERSIONS, measure, queries, samples, transport
from .audit import audit
from .measure import require
from .report import summarize

PLAN = Path(__file__).with_name("PLAN.md")


def environment(root):
    return dict(
        tcf=tcf.__version__,
        python=platform.python_version(),
        system=platform.platform(),
        processor=platform.processor(),
        zlib=zlib.ZLIB_RUNTIME_VERSION,
        timer=time.get_clock_info("perf_counter").resolution,
        gc=gc.get_threshold(),
        hash_seed=os.getenv("PYTHONHASHSEED"),
        detector="Cython" if HCC._detect_compositions_accelerated else "Python",
        commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        plan_sha256=hashlib.sha256((root / "README.md").read_bytes()).hexdigest(),
    )


def dump(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
        encoding="utf8",
    )


def prepare(root):
    """Only fresh lab directories are permitted. Never delete existing evidence."""
    root.mkdir(parents=True, exist_ok=False)
    for stage in ("inputs", "intermediates", "outputs"):
        (root / stage).mkdir()
    (root / "README.md").write_bytes(PLAN.read_bytes())
    dump(root / "outputs/environment.json", environment(root))


def finish(root):
    data = audit(root)
    require(
        hashlib.sha256((root / "README.md").read_bytes()).hexdigest()
        == data["environment"]["plan_sha256"],
        "plan changed",
    )
    stats = summarize(data)
    out = root / "outputs"
    # One aggregate per line within each section. Exclude input rows and answers.
    raw = []
    for label, entries in data.items():
        encoded = json.dumps(entries, allow_nan=False, separators=(",", ":"))
        if label in (
            "cases",
            "queries",
            "factorial",
            "work",
            "http",
            "startup",
            "hubs",
        ):
            encoded = (
                "{\n"
                + ",\n".join(
                    json.dumps(k)
                    + ":"
                    + json.dumps(v, allow_nan=False, separators=(",", ":"))
                    for k, v in entries.items()
                )
                + "\n}"
            )
        raw.append(json.dumps(label) + ":" + encoded)
    (out / "evidence.json").write_text(
        "{\n" + ",\n".join(raw) + "\n}\n", encoding="utf8"
    )
    dump(out / "summary.json", stats)
    provenance = [
        "# Populações locais extraídas pelo Shaper",
        "",
        "Sementes, seleção, colunas e distâncias em `inputs/manifest.json`.",
        "TPC-H é gerado. Os extremos usam o comprimento de uma amostra Adult.",
        "",
    ]
    for ds, m in data["hubs"].items():
        provenance.append(
            f"- {ds} · {m['table']} · {m['population']} linhas · SHA-256 {m['hub_sha256']}"
        )
    (root / "datasets-provenance.md").write_text(
        "\n".join(provenance) + "\n", encoding="utf8"
    )
    (root / "run.py").write_text(
        '"""Run from repository root, using the same wheel as the measurements."""\n'
        "import subprocess,sys\nfrom pathlib import Path\n"
        'subprocess.run([sys.executable,"-B","-m","scripts.bench_perf.api.run",'
        '"--out",str(Path(__file__).resolve().parent),"--audit"],check=True)\n',
        encoding="utf8",
    )
    p = stats["primary"]
    print(p)
    (root / "result.md").write_text(
        "# Resultado do piloto\n\n"
        f"{len(data['cases'])} entradas e {data['roundtrips']} reconstruções verificadas. "
        f"TCF+gzip / JSON+gzip em páginas de 30, mediana {p['median']:.5f}, "
        f"{p['wins']} fontes com redução, {p['losses']} com aumento, "
        f"{p['ties']} empates, p bilateral {p['p']}.\n\n"
        "Ver [índice](outputs/INDEX.md), [estimativas](outputs/summary.json) e "
        "[origens](datasets-provenance.md). Os tempos de rede externa são projeções.\n",
        encoding="utf8",
    )
    return stats


def compare_repeat(root, other, stats):
    """Check paired extraction and all wires before comparing technical repeats."""
    require(root != other, "expected a second run")
    again = finish(other)
    for stage in ("inputs", "intermediates"):
        left, right = root / stage, other / stage
        files = {p.name for p in left.iterdir()}
        require(files == {p.name for p in right.iterdir()}, stage)
        for name in files:
            require((left / name).read_bytes() == (right / name).read_bytes(), name)
    require(stats["primary"] == again["primary"], "primary endpoint changed")
    dump(
        root / "outputs/repeat.json",
        dict(
            identical_inputs_and_wires=True,
            panels_ms={
                k: {name: row["total_ms"] for name, row in group.items()}
                for k, group in again["panels"].items()
            },
            factorial=again["factorial"],
            queries=again["queries"]["1000"],
            thresholds={
                k: v["prefer"] for k, v in again["network"].items() if "-gz/" in k
            },
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--repeat", type=Path, help="Compare with another completed run"
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--accelerated", type=Path, help="Interpreter with the Cython build"
    )
    mode.add_argument(
        "--audit", action="store_true", help="Verify a completed private run"
    )
    args = parser.parse_args()
    root = args.out.resolve()
    require(
        tcf.__version__ in BASELINE_VERSIONS
        and not HCC._detect_compositions_accelerated,
        "run with a pure tcf-format baseline wheel",
    )
    if not args.audit:
        require(
            sys.version_info[:2] == (3, 13) and os.getenv("PYTHONHASHSEED") == "0",
            "use Python 3.13 and PYTHONHASHSEED=0",
        )
        python = args.accelerated.resolve(strict=True)
        prepare(root)
        manifest = samples.extract(root)
        measure.run(root, manifest)
        subprocess.run(
            [str(python), "-B", "-m", "scripts.bench_perf.api.factorial", str(root)],
            check=True,
        )
        queries.run(root, manifest)
        transport.loopback(root)
        transport.startup(root)
    stats = finish(root)
    if args.repeat:
        compare_repeat(root, args.repeat.resolve(strict=True), stats)


if __name__ == "__main__":
    main()
