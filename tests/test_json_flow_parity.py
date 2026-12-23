"""Paridade em UTF-8 entre JSON e TCF para entradas representáveis.

O contrato cobre a reconstrução do dado. Tipos mistos e formas sem
colunas têm limites próprios, descritos em docs/reference/json-equivalence.md.
"""

from __future__ import annotations

import json

import pytest

from tcf import decode, encode
from tcf.hierarchical import HierarchicalError


def _json_bytes(data):
    """A ordenação das chaves permite comparar tipos e o sinal de zero em cada nível."""
    return json.dumps(data, ensure_ascii=False, allow_nan=False, sort_keys=True).encode(
        "utf-8"
    )


class TestContratoA_DocOficial:
    def test_dup_lastwins_como_documentado(self):
        """Doc: "it ignores all but the last name-value pair for a given name"."""
        assert json.loads('{"x": 1, "x": 2, "x": 3}') == {"x": 3}

    def test_nan_emitido_por_default_como_documentado(self):
        """Doc: desvio DECLARADO — "Infinite and NaN number values are accepted and output"."""
        assert json.dumps(float("nan")) == "NaN"  # token fora da RFC 8259 §6, declarado

    def test_allow_nan_false_e_o_modo_estrito_documentado(self):
        """Doc: allow_nan=False -> ValueError "in strict compliance with the JSON specification"."""
        with pytest.raises(ValueError):
            json.dumps(float("nan"), allow_nan=False)

    def test_chave_nao_str_quebra_rt_como_documentado(self):
        """Doc: "loads(dumps(x)) != x if x has non-string keys" — o LOSSY é contrato declarado."""
        x = {1: "x"}
        assert json.loads(json.dumps(x)) != x

    def test_tuple_vira_list_como_documentado(self):
        """Doc (tabela): encode "list, tuple -> array"; decode "array -> list". Tipo não volta."""
        assert json.loads(json.dumps((1, 2))) == [1, 2]


PARIDADE = {
    "escalares": [{"id": 1, "nome": "Ana", "ok": True, "v": 1.5, "n": None}],
    "aninhado": [{"a": {"b": [1, 2]}, "c": [{"d": "x"}]}],
    "unicode": [{"a": "café 中文 🎉"}],
    # NFC (U+00E9) vs NFD (e + U+0301) = 2 chaves distintas. O NFD vai por ESCAPE:
    # escrito literal, editor/sync normaliza p/ NFC e as duas viram a MESMA chave —
    # o dict colapsa pra 1 e o caso deixa de testar o que se propoe, calado.
    "nfc-vs-nfd": [{"café": 1, "cafe\u0301": 2}],
    "tab-em-valor": [{"a": "x\ty"}],
    "nul-em-valor": [{"a": "x\x00y"}],
    "menos-zero": [{"a": -0.0}],
    "precisao": [{"a": 0.1 + 0.2}],
    "array-vazio": [{"a": []}],
    "objeto-vazio": [{"a": {}, "b": 1}],
    "null-em-campo": [{"a": None, "b": 1}],
    "ragged": [{"a": 1, "c": 2}, {"a": 3, "obs": "o", "c": 4}],
    # TCF ⊃ I-JSON: RFC 7493 §2.2 restringe a 2^53-1; int é D_json (RFC 8259 não limita) e RT-a
    "int-acima-2^53": [{"a": 2**53 + 1}],
    "int-gigante": [{"a": 10**30}],
    "chave-vazia": [{"": "x", "a": 1}],  # str "" é D_json ({"": v} é JSON válido)
    "lf-em-valor": [{"a": "x\ny"}],  # str com LF é D_json (multilinha real)
    "chave-com-lf": [{"a\nb": "x"}],
    "backslash-em-valor": [
        {"a": "C:\\temp\\x"}
    ],  # o escape-do-escape (custo: +1B por `\`)
    "backslash-e-lf": [{"a": "a\\b\nc\\\\d"}],  # composição adversarial
    "chave-vazia-e-lf": [
        {"": "x\ny", "a\nb": "\\"}
    ],  # nome vazio + LF em nome + `\` em valor
    "so-lf": [{"a": "\n", "b": "\n\n\n"}],
    "so-backslash": [{"a": "\\", "b": "\\\\"}],
    "cr-em-valor": [{"a": "x\ry"}],
    "crlf-em-valor": [{"a": "linha1\r\nlinha2"}],  # o par CRLF real (Windows)
    "cr-em-nome": [{"a\rb": "v"}],
    "raiz-objeto-unico": {"a": 1},
    "raiz-array-de-escalares": [1, 2],
    "raiz-escalar": 42,
    "raiz-string": "x",
    "raiz-nulo": None,
    "raiz-array-vazio": [],
    "raiz-lista-objeto-vazio": [{}],
    "raiz-objeto-vazio": {},
    "raiz-string-vazia": "",
    "raiz-array-em-array": [[1, 2], [3]],
}


@pytest.mark.parametrize("nome", PARIDADE)
def test_paridade_d_json(nome):
    docs = PARIDADE[nome]
    original = _json_bytes(docs)
    assert _json_bytes(json.loads(original)) == original
    wire = encode(docs).encode("utf-8")
    assert _json_bytes(decode(wire.decode("utf-8"))) == original


def test_raiz_tipo_exato_e_envelope_nunca_escapa():
    """A raiz preserva o tipo, inclusive em valores vazios."""
    for raiz in (
        [],
        [{}],
        [{}, {}],
        {},
        {"a": 1},
        [1, 2],
        42,
        "x",
        "",
        None,
        0,
        False,
        [[1], [2]],
    ):
        back = decode(encode(raiz))
        assert back == raiz and type(back) is type(raiz), f"{raiz!r} -> {back!r}"


FORA_DA_CLASSE = {
    # (dataset, por que está fora de D_json — pela DOC/norma, não por opinião)
    "nan": (
        [{"a": float("nan")}],
        "RFC 8259 §6 not permitted; doc CPython: extensão declarada",
    ),
    "mais-inf": ([{"a": float("inf")}], "idem"),
    "menos-inf": ([{"a": float("-inf")}], "idem"),
    "tuple": (
        [{"a": (1, 2)}],
        "tabela oficial: tuple->array; array->list — tipo não volta",
    ),
    "chave-int": ([{1: "x"}], 'doc: "loads(dumps(x)) != x if x has non-string keys"'),
    "chave-int-e-str": (
        [{1: "x", "1": "y"}],
        "coerção FABRICA duplicata no texto (medido)",
    ),
    "surrogate": (
        [{"a": "\ud800"}],
        "não-transmissível em UTF-8 (RFC 8259 §8.1; I-JSON §2.1)",
    ),
}


@pytest.mark.parametrize("nome", FORA_DA_CLASSE)
def test_fora_da_classe_tcf_recusa(nome):
    docs, _motivo = FORA_DA_CLASSE[nome]
    erro = UnicodeEncodeError if nome == "surrogate" else HierarchicalError
    with pytest.raises(erro):
        encode(docs).encode("utf-8")
