---
title: "BUG-DECODE-DROP-NAMES-SCHEMA: drop_names com schema numa coluna numérica inventa a coluna N e perde o tipo"
status: closed-fixed
priority: P2
severity: "R1 (nome e tipo trocados em silêncio, em combinação rara de opções)"
created: 2026-12-31
updated: 2027-01-02
gate: "correção em src/tcf só com aprovação explícita do owner (I5)"
target: "1.0.4"
blocked-by: []
related: [
      src/tcf/multi/core.py,
      tests/test_schema_param.py,
      tickets/T-FMT-CONTRACT-SIGNATURE.md,
      tickets/T-API-SCHEMA-PRESCRITIVO.md,
]
---

# BUG-DECODE-DROP-NAMES-SCHEMA

## Caso reproduzido na 1.0.3

**[probatório]** Numa tabela de **uma** coluna numérica, `drop_names=True` junto com
um `schema` que vence a disputa produz um wire que o `decode` lê errado: a tag de tipo `N` vira
nome de coluna, e os números voltam como texto.

### Reprodução

```python
from tcf import decode, encode
from tcf.natures.int_pad import IntPadSpec

t = {"v": list(range(1, 31))}

decode(encode(t, schema=IntPadSpec(3)))                   # {'v': [1, 2, ...]}      certo
decode(encode(t, drop_names=True))                        # {'0': [1, 2, ...]}      certo
decode(encode(t, schema=IntPadSpec(3), drop_names=True))  # {'N': ['1', '2', ...]}  ERRADO
```

O wire do terceiro caso começa com `#TCF1MN:ipad`.

### Alcance

Uma coluna só, com `schema` escalar ou na forma `schema={coluna: spec}`. Tabela e registros erram
igual, e a `view()` devolve o mesmo nome e tipo errados do `decode`. O `schema` precisa ter vencido
o `min()`; quando perde, o `:ipad` não é escrito e a leitura acerta.

### Causa

`src/tcf/multi/core.py` decide se a coluna única é anônima comparando o token inteiro com as
tags (`_bare in _TAGS`). O token aqui é `N:ipad`, com o sufixo da natureza, então a comparação
falha e o `N` segue como nome.

## Correção

O [parser comum](../src/tcf/multi/core.py) separa o modo e o sufixo de
natureza antes de interpretar a tag. Em uma coluna, `N:ipad` identifica
um número sem nome e `\N:ipad` preserva o nome literal `N`. O leitor aplica a
mesma regra a arquivos existentes. Os [testes de schema](../tests/test_schema_param.py)
conferem tabelas e registros tanto em `decode` quanto em `view`.

A assinatura do contrato de `drop_names` é tratada em
[`T-FMT-CONTRACT-SIGNATURE`](T-FMT-CONTRACT-SIGNATURE.md).

## Critério de aceite

- [x] O repro devolve `{'0': [1, 2, ...]}`, com inteiros.
- [x] O mesmo com registros (`#TCF1R`) e com `schema={coluna: spec}`.
- [x] `view()` do mesmo wire concorda com o `decode` em nome, tipo e contagem.
- [x] Coluna chamada `N` ou `B`, com e sem natureza, continua lida com o nome.
- [x] Suíte completa e os dois gates verdes, sem mudança de wire.
