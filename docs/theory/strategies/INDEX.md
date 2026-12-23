# Estratégias de compressão

Para entender o custo de uma coluna, siga as alternativas que o encoder avalia.
O modo gravado no arquivo identifica apenas a escolhida. Uma coluna literal
pode ter passado por busca de afixos e composição antes da emissão.

## Caminho de uma coluna

| Pergunta | Onde conferir |
|---|---|
| Como a entrada chega ao codec tabular ou hierárquico? | [API pública](../../reference/api.md), [roteamento](../../../src/tcf/encoder.py) e [hierarquia](../../../src/tcf/hierarchical.py) |
| O que o pré-pass observa? | [Características da coluna](../../../src/tcf/column_features.py), [cadência](../../../src/tcf/auto_cadence.py) e [comprimento mínimo](../../../src/tcf/auto_min_len.py) |
| Como os valores distintos compartilham prefixos e sufixos? | [OBAT](../../algorithms/OBAT.md), [busca](../../../src/tcf/core/online.py) e [preservação de forma](../../../src/tcf/obat_shape.py) |
| Como o corpo representa repetições, referências e sequências? | [HCC](../../algorithms/HCC.md), [composição e RLE adjacente](../../../src/tcf/composicional/syntax.py) e [seq-RLE](../../../src/tcf/composicional/hcc_seqrle.py) |
| Onde a estrutura dos dados influencia a escolha? | [Naturezas](../../../src/tcf/natures/), [dicionário](../../../src/tcf/multi/dict_v2b.py) e [split](../../../src/tcf/multi/split.py) |
| Qual modo foi emitido? | [Seleção por coluna](../../../src/tcf/multi/core.py), [SideOutputs](../../reference/side-outputs.md) e [formato](../../algorithms/TCF-format.md) |
| Quanto o leitor precisa materializar? | [Decoder](../../../src/tcf/decoder.py), [view](../../reference/lazy-view.md) e [custo de consulta](../conceitos/custo-da-consulta.md) |

## Como interpretar uma comparação

Na rota tabular, o dicionário codifica a lista de valores únicos pelo próprio
pipeline. O split aplica o encoder tabular aos campos extraídos. Por isso,
contar apenas as chamadas externas subestima o trabalho.

O [controle de camadas](../../../src/tcf/pipeline.py) atua em
`_encode_column`. Com `pre_pass=False`, só um pedido de diagnóstico
calcula as características. A detecção de cadência e a seleção automática
de comprimento mínimo ficam desligadas.
`obat_shape_preserve=False` mantém a busca básica do OBAT.
`hcc_seq_rle=False` mantém a composição e o RLE de valores adjacentes.
Na tabela, `fallback=False` dispensa a competição com os outros modos.
Colunas sem linhas têm representação própria para distingui-las de uma linha vazia.

Consulte os [parâmetros públicos](../../reference/encode-knobs.md) para configurar
a biblioteca e a [revisão pré-1.0](../../../tickets/T-PERF-BORDAS-E-MODOS-09.md#revisao-pre-10)
para os caminhos em estudo.
