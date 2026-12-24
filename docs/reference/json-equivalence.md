# TCF ↔ JSON: quasi-equivalências (referência)

TCF recebe o dado em memória que a linguagem constrói ao interpretar o JSON.
A biblioteca JSON cuida do texto JSON. `encode` e `decode` fazem a conversão entre
o dado e o texto TCF. Registros retangulares planos usam o marcador R
([ADR-0049](../adr/0049-marcador-r-a-forma-da-entrada-e-metadado.md)).
A rota hierárquica trata estruturas aninhadas.

## De um fluxo JSON para TCF

`json.loads` transforma a mensagem em valores Python. Entregue esses valores a
`encode`. Se já tem os registros em memória, pule o passo de JSON. Passar o
texto JSON diretamente codifica uma única string.

```python
import json
from tcf import encode, decode, view

mensagem = '[{"cidade":"Natal","n":3},{"cidade":"Natal","n":4}]'
registros = json.loads(mensagem)
texto = encode(registros)
assert texto.startswith("#TCF1R")
assert decode(texto) == registros
assert view(texto).group_count("cidade") == {"Natal": 2}

# Reponha JSON se o consumidor ainda o exigir.
resposta = json.dumps(decode(texto), ensure_ascii=False, allow_nan=False)
assert json.loads(resposta) == registros
```

| Operação | JSON | TCF |
|---|---|---|
| Valores para texto | `json.dumps(x)` | `encode(x)` |
| Texto para valores | `json.loads(texto)` | `decode(texto)` |
| Arquivo em UTF-8 e LF | `path.write_bytes(json.dumps(x).encode("utf-8"))` | `path.write_bytes(encode(x).encode("utf-8"))` |
| Ler arquivo | `json.loads(path.read_bytes())` | `decode(path.read_bytes().decode("utf-8"))` |
| Contar registros de tabela | `len(json.loads(texto))` | `view(texto).count()` |

O transporte precisa aceitar texto TCF nas duas pontas. Mantenha JSON para
clientes que exigem JSON. O que se preserva é o valor aceito, incluindo
nulos e tipos. Espaços, escapes e chaves duplicadas que o parser JSON já
descartou não voltam. Evite `sort_by` quando a ordem importa e `drop_names`
quando o destinatário depende dos nomes. Use o carimbo padrão para arquivos.
Para entradas externas, limite tamanho, memória e tempo fora do processo.
`max_length` atua por coluna e por nível de array. Consulte a [API](api.md).

### Arquivos de controle

Para um arquivo gravado por `tcf-format==1.0.0`, use esse pacote em ambiente
isolado para recuperar os valores. Guarde o arquivo original. Para dados
compatíveis com JSON, transporte os valores por JSON UTF-8 com `allow_nan=False`
para o ambiente novo. Recodifique, decodifique e compare o JSON compacto das
duas reconstruções preservando ordem e tipos. Mantenha também os esquemas
externos necessários. Evite trocar só o prefixo. Uma referência junto a um
literal pode formar uma assinatura no corpo. Atualize consumidores antes de
produtores, pois o pacote 1.0.0 pode interpretar `#TCF1` como texto comum.

## 1. A classe D_json (o que o TCF traduz de JSON)

**D_json** = a imagem do que a lib json gera na linguagem, definida pela **tabela oficial de
conversão** do módulo `json` (CPython) + RFC 8259/7493:

```
dict[str, D]  ·  list[D]  ·  str (Unicode transmissível)  ·  int  ·  float FINITO
              ·  True  ·  False  ·  None       (e qualquer um deles na RAIZ)
```

A [suíte de paridade](../../tests/test_json_flow_parity.py) verifica em UTF-8
os exemplos aceitos pelos dois formatos. Ao comparar as reconstruções, ordena
as chaves e preserva as diferenças entre `false`, `0`, `0.0` e `-0.0`.
Há limites de representação mesmo entre valores JSON válidos, como uniões
de tipos na mesma coluna. A seção 4 descreve essas restrições.

## 2. Como a entrada escolhe a rota

Os exemplos identificam casos de [PARIDADE](../../tests/test_json_flow_parity.py).
A coluna central mostra o início do cabeçalho, suficiente para distinguir a rota.

| Caso | Prefixo | O que a leitura preserva |
|---|---|---|
| `escalares` | `#TCF1R` | Lista de registros com campos textuais, numéricos, booleanos e nulos |
| `null-em-campo` | `#TCF1R` | Nulo explícito em campo presente |
| `ragged` | `#TCF1H` | Um campo ausente continua ausente |
| `aninhado`, `raiz-array-em-array` | `#TCF1H` | Objetos, contagens e listas internas |
| `raiz-array-de-escalares` | `#TCF1n` | Lista de números |
| `raiz-objeto-unico` | `#TCF1H#O` | Objeto na raiz |
| `raiz-escalar`, `raiz-string`, `raiz-nulo` | `#TCF1H#V` | Valor escalar e seu tipo |
| `raiz-array-vazio` | `#TCF1` seguido de LF | Lista vazia |
| `raiz-lista-objeto-vazio` | `#TCF1H#D1` | Lista com um objeto vazio |
| `raiz-objeto-vazio` | `#TCF1H#E` | Objeto vazio na raiz |

A suíte cobre também nomes vazios, quebras de linha, barras invertidas,
tabulações, caracteres nulos e chaves distintas em NFC e NFD.
A [referência da API](api.md) descreve a seleção de rota para tabelas por coluna.

## 3. Precisão numérica

Os casos `int-acima-2^53` e `int-gigante` verificam a reconstrução exata de
inteiros grandes no Python. Ao exportar para outro sistema, confira se o leitor
mantém essa precisão. O teste `menos-zero` verifica o sinal de `-0.0`.

## 4. Limites de representação

| Entrada | Resultado | Motivo |
|---|---|---|
| **NaN / ±Infinity** | fail-loud | RFC 8259 §6 não permite; NaN quebra RT (`nan != nan`). O Python emite por default (extensão declarada) |
| **tuple** | fail-loud | a tabela oficial mapeia tuple→array→list: o tipo não volta |
| **chave não-string** | fail-loud tipado | o `json.dumps` coage e **perde** (`loads(dumps(x)) != x`) |
| **lone surrogate** | fail-loud | não é UTF-8 transmissível (RFC 8259 §8.1; I-JSON §2.1) |
| Escalares de tipos diferentes no mesmo campo, como `[1, "a"]` | Erro | A coluna exige um tipo representável. A união de booleanos e strings tem uma rota própria em coluna avulsa. |
| Objeto em que todas as folhas são objetos vazios, como `{"a": {}}` | Erro | Falta uma coluna que registre o número de ocorrências. |

Uma coluna avulsa que mistura booleanos e strings, com nulos opcionais,
preserva os tipos pela rota `#TCF1bB` e emite um aviso. Os índices 0, 1 e 2
representam nulo, falso e verdadeiro. As strings começam no índice 3
([ADR-0039](../adr/0039-lazytype-bool-cabeca-congelada-extras.md)).

O formato hierárquico limita a profundidade total a 128 níveis de objetos
e arrays. O [encoder e o leitor](../../src/tcf/hierarchical.py) sinalizam
`HierarchicalError` ao exceder o limite. Na reconstrução, a ordem das chaves
segue a primeira ocorrência no esquema. Isso pode mudar a ordem textual de
um JSON gerado a partir do resultado.

## Referências

- [Formato TCF](../algorithms/TCF-format.md)
- [Paridade e tipos na raiz](../../tests/test_json_flow_parity.py)
- [Reconstrução de estruturas hierárquicas](../../tests/test_hierarchical_rt.py)
