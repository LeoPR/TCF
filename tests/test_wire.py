"""O primeiro contrato público tem assinatura independente do pacote."""

import json
from pathlib import Path

import pytest

from tcf import decode, encode, view


@pytest.mark.parametrize(
    "name,expected",
    [
        ("lista", [102, 106, 106, 107, 107, 110, 111, 111, 115]),
        ("tabela", {"N": ["Sul", "Norte"] * 20, "n": [1, None] * 20}),
        (
            "registros",
            [
                {"nome": "Ana", "ativo": True},
                {"nome": "João", "ativo": None},
                {"nome": "Lia", "ativo": False},
            ],
        ),
        ("aninhado", {"loja": {"cidade": "São Paulo", "itens": [5, 6.5]}}),
    ],
)
def test_read_published_tcf1(name, expected):
    """Os escritores v1.0.1 e v1.0.3 emitiram os mesmos quatro arquivos."""
    path = Path(__file__).resolve().parents[1] / "datasets" / "samples" / "tcf1"
    wire = (path / f"{name}.tcf").read_bytes().decode("utf-8")
    # JSON distingue true, 1 e 1.0 e preserva a ordem das chaves.
    assert json.dumps(decode(wire)) == json.dumps(expected)


@pytest.mark.parametrize("suffix", ["", ".", "1", ".1"])
@pytest.mark.parametrize("stamp", [True, False])
def test_pseudo_header_after_literal_and_reference(suffix, stamp):
    # O codificador pode escrever "abcdefg" como referência 1.
    # A concatenação com o literal anterior não pode virar uma assinatura.
    data = ["abcdefg", "#TCF" + suffix + "abcdefg", "#TCF1", "#TCF1.1M"]
    wire = encode(data, stamp=stamp)
    assert decode(wire) == data
    assert view(wire).count() == len(data)


def test_reference_after_literal_is_escaped():
    data = ["abcdefg", "#TCFabcdefg"]
    wire = encode(data)
    assert decode(wire) == data
    assert wire == "#TCF1\nabcdefg\n\\#TCF1\n"


@pytest.mark.parametrize("reader", [decode, view])
def test_truncated_signature(reader):
    with pytest.raises(ValueError):
        reader("#TCF1")
