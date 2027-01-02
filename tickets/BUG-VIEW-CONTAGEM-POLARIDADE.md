---
title: "BUG-VIEW-CONTAGEM-POLARIDADE: count e nrows perdem linhas em lista única com sequência de repetições"
status: closed-fixed
priority: P1
severity: "R1 (resposta errada e silenciosa na API pública)"
created: 2026-12-31
updated: 2027-01-02
gate: "correção em src/tcf só com aprovação explícita do owner (I5)"
target: "1.0.4"
blocked-by: []
related: [
      src/tcf/composicional/hcc_seqrle.py,
      src/tcf/view.py,
      tests/test_tcf_lazy.py,
      tickets/BUG-VIEW-COLUNA-VAZIA-UNICO-FANTASMA.md,
      tickets/BUG-VIEW-UMA-STRING-VAZIA.md,
]
---

# BUG-VIEW-CONTAGEM-POLARIDADE

## Caso reproduzido na 1.0.3

**[probatório]** Em algumas listas únicas ordenadas com valores repetidos,
`view(w).count()` e `.nrows` devolvem menos linhas do que o wire contém, sem aviso. O
`select()` do mesmo wire levanta `ValueError`. O `decode` acerta.

### Reprodução

```python
from tcf import decode, encode, view

x = [102, 106, 106, 107, 107, 110, 111, 111, 115]
w = encode(x)              # '#TCF1n!!\n102\n*2+1|*!2|!106\n110\n*2|111\n115\n'

len(decode(w))             # 9           certo
view(w).count()            # 7           ERRADO
view(w).nrows              # 7           ERRADO
list(view(w).select())     # ValueError: colunas com n_rows divergentes na projeção
```

### Alcance

Só listas únicas. O delimitador de polaridade existe apenas em wires de uma coluna, e
nenhuma das 500 tabelas de uma coluna testadas errou. Entre 3.000 listas ordenadas de
inteiros (3 a 14 itens, valores de 100 a 118, semente 7), 163 erraram.

`group_count` e `sum` do mesmo wire respondem certo.

### Causa

A linha `*2+1|*!2|!106` declara uma sequência de 2 passos, e cada passo repete 2 vezes: são
4 linhas. `_linhas_declaradas` (`src/tcf/composicional/hcc_seqrle.py`) lê o contador externo
e chama `_contador_declarado` sobre `*!2|!106`. Essa função para no `!` do delimitador de
polaridade, não encontra dígito e devolve 0, que vira 1. A conta sai 2 em vez de 4.

`_n_somado` (`src/tcf/view.py`) usa essa mesma função.

## Correção

A `view` usa o delimitador do cabeçalho ao ler o contador interno.
O contador externo fica fora da região polarizada. A contagem continua
sem materializar os valores. O `decode` remove a polaridade antes de
conferir o limite de expansão.

Os [testes de contagem](../tests/test_tcf_lazy.py) cobrem o
[arquivo publicado](../datasets/samples/tcf1/lista.tcf), os dois lados
do limite e sequências sorteadas com uma semente fixa.

## Critério de aceite

- [x] O repro acima devolve 9 em `count()` e `nrows`, e `select()` devolve as 9 linhas.
- [x] Teste de propriedade permanente, com semente: para listas ordenadas com repetição de
      `int`, `float` e `str`, e para tabelas, `view(w).count() == len(decode(w))`. É o
      critério de
      [`BUG-VIEW-COLUNA-VAZIA-UNICO-FANTASMA`](BUG-VIEW-COLUNA-VAZIA-UNICO-FANTASMA.md).
- [x] `max_length` conferido nessa forma, nos dois lados do limite.
- [x] Suíte completa e os dois gates verdes, sem mudança de wire.
