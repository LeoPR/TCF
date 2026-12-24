"""O primeiro contrato público tem assinatura independente do pacote."""

import pytest

from tcf import decode, encode, view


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
