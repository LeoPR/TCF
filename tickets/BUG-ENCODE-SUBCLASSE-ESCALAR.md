---
title: "BUG-ENCODE-SUBCLASSE-ESCALAR: Enum e subclasse de número são gravados como outro valor em tabela e registros"
status: closed-fixed
priority: P1
severity: "R1 (valor ou tipo trocado em silêncio no round-trip)"
created: 2026-12-31
updated: 2027-01-02
gate: "correção em src/tcf só com aprovação explícita do owner (I5)"
target: "1.0.4"
blocked-by: []
related: [
      src/tcf/multi/core.py,
      src/tcf/encoder.py,
      src/tcf/hierarchical.py,
      docs/reference/api.md,
      tests/test_f0_boundary_fixes.py,
]
---

# BUG-ENCODE-SUBCLASSE-ESCALAR

## Caso reproduzido na 1.0.3

**[probatório]** Um valor que é subclasse de `int`, `float` ou `str` entra em
tabela e em registros sem erro, e volta diferente. O caso mais grave é o `Enum` com tipo
misturado, que grava o **nome** do membro no lugar do valor.

### Reprodução

```python
import enum
from tcf import decode, encode

class S(str, enum.Enum):
    A = "a"

class F(float):
    pass

decode(encode({"a": [S.A]}))              # {'a': ['S.A']}       o valor é 'a'
decode(encode({"a": [F(1.5)]}))           # {'a': ['1.5']}       número voltou texto
decode(encode({"a": [F(1.5), 2.5]}))      # {'a': ['1.5', '2.5']}
decode(encode({"a": [1.5, F(2.5)]}))      # {'a': [1.5, 2.5]}    a ordem decide
```

### Rotas afetadas

Os valores de base esperados são `1`, `1`, `1.5` e `"a"`.

| entrada | tabela e registros | lista única | aninhado |
|---|---|---|---|
| `class X(int, Enum)` | `'X.A'` | `1` | `1` |
| `IntEnum`, Python 3.11 em diante | `'1'` | `1` | `1` |
| `IntEnum`, Python 3.10 | `'E.A'` | `1` | `1` |
| `class G(float, Enum)` | `'G.A'` | `1.5` | `1.5` |
| `class S(str, Enum)` | `'S.A'` | `'S.A'` | `'a'` |
| subclasse simples de `int` ou `float` | texto | número | número |
| `StrEnum`, subclasse simples de `str` | certo | certo | certo |

Três consequências:

- A mesma entrada volta diferente conforme a rota.
- Com `IntEnum`, o wire depende da versão do Python que escreveu.
- `np.float64` é subclasse de `float` e cai no mesmo caminho.

### Causa

Dois pontos de `src/tcf/multi/core.py`:

1. **A tag do tipo** vem de `_TAG_DO_TIPO.get(type(primeiro))`. A busca é por tipo exato,
   então a subclasse não recebe tag e a coluna é lida como texto. Só o primeiro valor não
   nulo é consultado, e por isso a ordem decide.
2. **O texto da célula** vem de `str(v)` em `_to_str`. Num `Enum`, `str()` devolve o nome do
   membro.

A rota hierárquica usa `isinstance` e acerta os quatro casos. O dispatch da lista única aceita
qualquer subclasse de `str` e grava com `str()`.

O contrato em [`api.md`](../docs/reference/api.md) promete erro explícito para tipo fora do
JSON, e o JSON trata essas subclasses como o tipo de base.

## Correção

O [escritor](../src/tcf/multi/core.py) determina a família por tipo de base,
com `bool` antes de `int`. A grafia de cada escalar usa o valor armazenado,
mesmo quando a subclasse redefine a apresentação. Consulte o
[contrato da API](../docs/reference/api.md). Arquivos que já contêm o nome
do membro no lugar do valor precisam dos dados originais para recodificação.

O [teste das quatro rotas](../tests/test_f0_boundary_fixes.py) verifica
valores esperados explícitos e compara a escrita paralela com a serial.
A verificação local também cobriu `StrEnum` e `numpy.float64`.

## Critério de aceite

- [x] As linhas da tabela acima devolvem o valor de base nas quatro formas de entrada.
- [x] As duas ordens (nativo primeiro, subclasse primeiro) e o caso com `None` na frente.
- [x] Mesmo wire para `IntEnum` no Python 3.10 e no 3.11.
- [x] `encode` com `parallel=2` devolve o mesmo wire da execução em série.
- [x] Suíte completa e os dois gates verdes. O wire de tipos nativos não muda.
