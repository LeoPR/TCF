"""Orçamento de elementos antes de materializar cada coluna e nível de array."""

import pytest

from tcf import decode, encode, view
from tcf.composicional import hcc_seqrle, syntax
from tcf.multi import _decode_struct_split


@pytest.mark.parametrize(
    "wire",
    [
        "x\n*999999999|y\n",
        "x\n*99999999+1|y\n",
    ],
)
def test_limite_padrao(wire):
    with pytest.raises(ValueError, match="excede o teto.*max_length"):
        decode(wire)


@pytest.mark.parametrize("bad", [-1, "x", 1.5, False, True])
def test_limite_invalido_antes_de_rotear(bad):
    with pytest.raises(ValueError, match="max_length deve ser int"):
        decode(encode([]), max_length=bad)


@pytest.mark.parametrize(
    "data, prefix, limit",
    [
        (["ok"] * 5000, "#TCF.8\n", 5000),
        ([f"pedido-2026-{i:05d}" for i in range(5000)], "#TCF.8!", 5000),
        ([True, False] * 25, "#TCF.8b1", 50),
        ([None, False, True] * 25, "#TCF.8b2", 75),
        (["SP", "RJ"] * 40, "#TCF.8B", 80),
        ([1, 2] * 60, "#TCF.8nB", 120),
        ({"a": ["a", "b", "c"], "b": ["x", "y", "z"]}, "#TCF.8M!", 3),
        ({"a": ["SP", "RJ"] * 40}, "#TCF.8M@", 80),
        ({"a": [f"{i * 97}.{i % 100:02d}" for i in range(80)]}, "#TCF.8M%", 80),
        ([{"x": i} for i in range(3)], "#TCF.8R", 3),
        ([{"x": {"y": str(i)}} for i in range(5)], "#TCF.8H", 5),
        ([{}, {}, {}], "#TCF.8H#D", 3),
        ({"id": 1, "v": [1, 2, 3]}, "#TCF.8H#O", 3),
        ([[1, 2], [3]], "#TCF.8H#V", 3),
        ([{"v": [1, 2]}, {"v": [3, 4]}], "#TCF.8H", 4),
    ],
    ids=[
        "rle",
        "seq",
        "bool",
        "ternario",
        "dominio",
        "numeros",
        "raw",
        "dict",
        "split",
        "registros",
        "aninhado",
        "vazios",
        "objeto",
        "arrays",
        "soma-por-nivel",
    ],
)
def test_limite_por_rota(data, prefix, limit):
    wire = encode(data)
    assert wire.startswith(prefix)
    assert decode(wire) == data
    assert decode(wire, max_length=limit) == data
    with pytest.raises(ValueError, match="max_length"):
        decode(wire, max_length=limit - 1)


def test_dominio_apos_os_indices():
    from tcf.composicional.dominio_bn import candidatos
    from tcf.encoder import _encode_column

    values = ["SP", "MG"] * 8
    _, wire = candidatos(values, _encode_column, None)
    assert wire.startswith("#TCF.8C")
    assert decode(wire, max_length=len(values)) == values
    with pytest.raises(ValueError, match="max_length"):
        decode(wire, max_length=len(values) - 1)


def test_limite_de_uniao_inclui_cabeca_e_extras():
    data = [True, "sim", None] * 15
    with pytest.warns(UserWarning, match="MISTOS"):
        wire = encode(data)
    assert wire.startswith("#TCF.8bB")
    assert decode(wire, max_length=len(data)) == data
    with pytest.raises(ValueError, match="max_length"):
        decode(wire, max_length=len(data) - 1)


def test_zero_e_override_maior_chegam_a_subcoluna(monkeypatch):
    data = {"a": ["x"] * 5, "b": ["y"] * 5}
    wire = encode(data, fallback=False)
    monkeypatch.setattr(syntax, "MAX_LENGTH_PADRAO", 4)
    with pytest.raises(ValueError, match="max_length"):
        decode(wire)
    for limit in (0, 6):
        assert decode(wire, max_length=limit) == data


@pytest.mark.parametrize(
    "wire",
    [
        "*6|x\n*5+1|\\10\n",
        "*4+1|*3|\\10\n",
        "*6|x\n*6~1,2|\\10\n",
    ],
)
def test_preflight_antes_do_primeiro_delta(monkeypatch, wire):
    def unexpected(*args):
        pytest.fail("a expansão começou antes da verificação do teto")

    monkeypatch.setattr(hcc_seqrle, "shift_escape_digits", unexpected)
    with pytest.raises(ValueError, match="max_length"):
        decode(wire, max_length=10)


def test_rle_acumulado():
    wire = "x\n" + "*9|y\n" * 3
    assert len(decode(wire, max_length=28)) == 28
    with pytest.raises(ValueError, match="max_length"):
        decode(wire, max_length=27)


@pytest.mark.parametrize("body", [b"-1\n", b"3\n-3:", b"3\n12:", b"2\n0:"])
def test_template_split_exige_progresso_e_tamanhos_validos(body):
    with pytest.raises(ValueError, match="slot split"):
        _decode_struct_split(body)


@pytest.mark.parametrize("invalid", ["3..1", "1..4"])
def test_intervalo_usa_apenas_fragmentos_declarados(invalid):
    start = "a\nb\nc\n"
    assert decode(start + "1..3\n")[-1] == "abc"
    with pytest.raises(ValueError, match="intervalo"):
        decode(start + invalid + "\n")


def test_teto_antes_da_remontagem(monkeypatch):
    import tcf.hierarchical as hier

    wire = encode([{}, {}, {}])

    def unexpected(*args):
        pytest.fail("a remontagem começou antes da verificação do teto")

    monkeypatch.setattr(hier, "range", unexpected, raising=False)
    with pytest.raises(ValueError, match="max_length"):
        decode(wire, max_length=2)


def test_subtabela_de_digitos_nao_admite_outro_split():
    data = {"c0": [f"{i * 97}.{i % 100:02d}" for i in range(80)], "c1": ["1"] * 80}
    sub = encode(data)
    assert sub.startswith("#TCF.8M%")
    with pytest.raises(ValueError, match="split aninhado"):
        _decode_struct_split(b"7\n0:1:.0:" + sub.encode())


def test_projecao_vazia_respeita_teto_antes_de_alocar(monkeypatch):
    monkeypatch.setattr(syntax, "MAX_LENGTH_PADRAO", 3)
    v = view(encode(["x"] * 4))
    assert v.count() == 4
    assert v.select([], idx=range(3)) == [{}, {}, {}]
    with pytest.raises(ValueError, match="max_length"):
        v.select([])


@pytest.mark.parametrize("extra", [False, True])
def test_projecao_recusa_coluna_curta_ou_longa(extra):
    blob = encode({"a": ["x", "y", "z"], "b": ["p", "q", "r"]})
    v = view(blob + "\nj" if extra else blob[:-2])
    with pytest.warns(UserWarning, match="divergentes"):
        assert v.count() == 3
    with pytest.raises(ValueError, match="n_rows divergentes"):
        v.select("b")


def test_element_limit_counts_columns_separately_from_character_volume():
    # Same element budget, different widths and intermediate fragment sizes.
    table = {f"c{i}": ["x" * 2048, "y"] for i in range(20)}
    wire = encode(table)
    assert decode(wire, max_length=2) == table
    assert view(wire).select("c0") == [{"c0": value} for value in table["c0"]]
    with pytest.raises(ValueError, match="max_length"):
        decode(wire, max_length=1)
    # Each composition makes a new fragment. The budget counts output rows.
    assert decode("x\n1~1\n2~2\n", max_length=3) == ["x", "xx", "xxxx"]


@pytest.mark.parametrize("prefix", ["!", "@", "%"])
def test_escaped_mode_marker_only_at_start(prefix):
    data = {f"{prefix}a{prefix}": ["abc", "def"]}
    wire = encode(data)
    assert decode(wire) == data
    assert view(wire).columns == list(data)
    damaged = wire.replace(f"a{prefix}", f"a\\{prefix}", 1)
    assert damaged != wire
    for reader in (decode, view):
        with pytest.raises(ValueError, match="escape de prefixo"):
            reader(damaged)
