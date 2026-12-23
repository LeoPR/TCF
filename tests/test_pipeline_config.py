"""Políticas do encoder, equivalência do padrão e efeito da cadência."""

from __future__ import annotations

import csv
import random
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from tcf import PipelineConfig, SideOutputs, decode, encode


ROOT = Path(__file__).resolve().parent.parent
DATASETS = ROOT / "datasets" / "synthetic"


def _load_d17a() -> dict[str, list[str]]:
    with (DATASETS / "D17a-multi-column-mixed.csv").open(encoding="utf-8") as f:
        r = csv.reader(f)
        header = next(r)
        cols = {h: [] for h in header}
        for row in r:
            for h, v in zip(header, row):
                cols[h].append(v)
    return cols


class TestPipelineConfigDefault:
    """Default config = comportamento canonical M10."""

    def test_default_all_layers_on(self):
        cfg = PipelineConfig()
        assert cfg.pre_pass is True
        assert cfg.obat_shape_preserve is True
        assert cfg.hcc_seq_rle is True

    def test_default_is_frozen(self):
        cfg = PipelineConfig()
        with pytest.raises(FrozenInstanceError):
            cfg.pre_pass = False

    def test_d17a_explicit_default_byte_identical(self):
        """A configuração explícita e o diagnóstico preservam o mesmo texto."""
        cols = _load_d17a()
        text = encode(cols)
        assert text == encode(cols, layers=PipelineConfig())
        assert text == encode(cols, side_outputs=SideOutputs())


@pytest.mark.parametrize(
    "config,check_change",
    [
        (PipelineConfig(hcc_seq_rle=False), True),
        (PipelineConfig(pre_pass=False), True),
        (PipelineConfig(obat_shape_preserve=False), False),
        (
            PipelineConfig(
                pre_pass=False, obat_shape_preserve=False, hcc_seq_rle=False
            ),
            False,
        ),
    ],
    ids=["sem_seq", "sem_pre_pass", "sem_dica", "sem_opcionais"],
)
def test_d17a_camadas(config, check_change):
    cols = _load_d17a()
    text = encode(cols, layers=config)
    assert decode(text) == cols
    if check_change:
        assert text != encode(cols)


def test_seq_rle_em_subredes():
    """O mesmo prefixo e um contador crescente permitem compactar blocos inteiros."""
    rng = random.Random(42)
    prefixes = [".".join(str(rng.randrange(256)) for _ in range(3)) for _ in range(10)]
    ips = [f"{prefix}.{i}" for prefix in prefixes for i in range(100)]
    with_seq = encode(ips)
    without_seq = encode(ips, layers=PipelineConfig(hcc_seq_rle=False))
    assert decode(with_seq) == decode(without_seq) == ips
    assert len(with_seq.encode("utf-8")) < len(without_seq.encode("utf-8")) // 10


@pytest.mark.parametrize(
    "data", [["abc", "abcd", "abcde"], {"a": ["1", "2"], "b": ["x", "y"]}]
)
@pytest.mark.parametrize("seq", [True, False])
def test_layers_em_coluna_e_tabela(data, seq):
    assert decode(encode(data, layers=PipelineConfig(hcc_seq_rle=seq))) == data


class TestPipelineConfigD1D9Invariant:
    """Igualdade do texto ao tornar a configuração padrão explícita."""

    @pytest.mark.parametrize(
        "name",
        [
            "D1-emails-simples",
            "D2-emails-quote-id",
            "D3-stress-substring",
            "D4-caos-mix",
            "D5-padroes-multiplos",
            "D6-poucos-em-ruido",
            "D7-aninhamento",
            "D8-cabeca-cauda",
            "D9-frequencia-alta",
        ],
    )
    def test_explicit_default_matches_implicit(self, name):
        """A configuração explícita preserva até os desempates."""
        path = DATASETS / f"{name}.csv"
        with path.open(encoding="utf-8") as f:
            r = csv.reader(f)
            next(r)
            values = [row[0] for row in r if row]

        text_implicit = encode(values)
        text_explicit = encode(values, layers=PipelineConfig())
        assert text_implicit == text_explicit, (
            f"D1-D9 byte-canonical broken with default PipelineConfig em {name}"
        )

        # RT
        assert decode(text_explicit) == values
