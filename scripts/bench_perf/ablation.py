"""Compara políticas de busca e implementações do detector em processo serial."""

from __future__ import annotations

import argparse
import csv
import json
import platform
import random
from functools import partial
from itertools import islice
from pathlib import Path
from unittest.mock import patch

import tcf
from tcf.composicional.syntax import M8AVirtualRefsSyntax as HCC

from .layers import perfil_de
from .probes import medir

DATA = Path(__file__).resolve().parents[2] / "datasets"
POLICIES = {
    "padrao": {},
    "sem_seq": {"layers": tcf.PipelineConfig(hcc_seq_rle=False)},
    "sem_opcionais": {
        "layers": tcf.PipelineConfig(
            pre_pass=False, obat_shape_preserve=False, hcc_seq_rle=False
        )
    },
    "sem_disputa": {"fallback": False},
}


def cases():
    """A ordem é uma variável independente. As células são sempre strings."""
    for name, rel in [
        ("ids", "synthetic/D16b-ids-4digits.csv"),
        ("misto", "synthetic/D17a-multi-column-mixed.csv"),
        ("texto", "samples/tpch-sf001/lcomment-2k.csv"),
        ("produtos", "samples/online-retail/description-2k.csv"),
    ]:
        with (DATA / rel).open(encoding="utf-8", newline="") as fp:
            rows = list(islice(csv.DictReader(fp), 100))
        yield name, rel, rows
        if name == "ids":
            shuffled = rows.copy()
            random.Random(411).shuffle(shuffled)
            yield "permutacao", rel, shuffled


def canonical(rows):
    return json.dumps(
        rows, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode()


def run(out: Path):
    # Cada execução tem diretório exclusivo para não misturar artefatos.
    out.mkdir(parents=True, exist_ok=False)
    inputs, mid, outputs = [out / s for s in ("inputs", "intermediates", "outputs")]
    for folder in (inputs, mid, outputs):
        folder.mkdir()
    backends = {"python": HCC._detect_compositions_py}
    if HCC._detect_compositions_accelerated:
        backends["cython"] = HCC._detect_compositions

    index = [
        "# Comparação de políticas e implementações",
        "",
        "Medianas em µs por chamada. As contagens incluem subcolunas.",
        "",
        "| Entrada | Política e detector | Bytes | Pré-análise | OBAT | HCC | Escrita | Leitura | Prova |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    records = []
    for case, rel, rows in cases():
        original = inputs / f"{case}.entrada.json"
        normalized = mid / f"{case}.json"
        original.write_bytes(canonical(rows))
        normalized.write_bytes(canonical(json.loads(original.read_bytes())))
        if original.read_bytes() != normalized.read_bytes():
            raise ValueError(f"{case}: normalização divergente")
        for policy, options in POLICIES.items():
            reference = None
            for backend, detect in backends.items():
                label = f"{case}-{policy}-{backend}"
                path = outputs / f"{label}.tcf"
                rt = outputs / f"{label}.roundtrip.json"
                # A troca é local ao processo, inclusive se uma verificação falhar.
                with patch.object(HCC, "_detect_compositions", detect):
                    encode = partial(tcf.encode, rows, **options)
                    text, stats = perfil_de(encode)
                    if not stats["bytes_identicos"]:
                        raise ValueError(f"{label}: instrumentação alterou a saída")
                    path.write_bytes(text.encode("utf-8"))
                    raw = path.read_bytes()
                    wire = raw.decode("utf-8")
                    rt.write_bytes(canonical(tcf.decode(wire)))
                    if rt.read_bytes() != normalized.read_bytes() or wire != text:
                        raise ValueError(f"{label}: falha de round-trip")
                    if reference is not None and raw != reference:
                        raise ValueError(
                            f"{label}: textos diferentes entre implementações"
                        )
                    reference = raw
                    enc = medir(encode)
                    dec = medir(partial(tcf.decode, wire))
                if canonical(rows) != original.read_bytes():
                    raise ValueError(f"{label}: entrada alterada")
                records.append(
                    dict(
                        case=case,
                        source=rel,
                        rows=len(rows),
                        policy=policy,
                        backend=backend,
                        size=len(raw),
                        layers=stats,
                        encode=enc,
                        decode=dec,
                    )
                )
                index.append(
                    f"| [{case}](../inputs/{original.name}) | {policy} · {backend} | {len(raw)} | "
                    f"{stats.get('prepass', {}).get('n_calls', 0)} | "
                    f"{stats['obat']['n_calls']} | {stats['hcc']['n_calls']} | "
                    f"{enc['median_ns'] / 1000:.1f} | {dec['median_ns'] / 1000:.1f} | "
                    f"RT [texto]({path.name}) · [retorno]({rt.name}) |"
                )
    report = dict(
        tcf=tcf.__version__,
        python=platform.python_version(),
        platform=platform.platform(),
        backends=list(backends),
        records=records,
    )
    (outputs / "medidas.json").write_bytes(canonical(report))
    index += ["", "[Amostras, ambiente e dispersão](medidas.json)"]
    (outputs / "INDEX.md").write_bytes(("\n".join(index) + "\n").encode())
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, required=True, help="diretório novo de evidência"
    )
    dest = parser.parse_args().out
    result = run(dest)
    print(
        len(result["records"]), "casos com round-trip,", ", ".join(result["backends"])
    )
    print(dest / "outputs/INDEX.md")
