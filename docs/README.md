# TCF: o manual

Documentação do **TCF (Tabular Compact Format)**, um formato tabular textual e lossless: o
resultado comprimido continua sendo texto que você abre e lê.

> **Formato 1.0 (`#TCF1`, ADR-0053)**: o core combina dois mecanismos de compressão,
> **OBAT** (Online Bidirectional Affix Tokenizer) e **HCC** (Hierarchical Compositional
> Coding), com fallback, dicionário, split estrutural, cabeçalho compacto e uma consulta
> somente leitura (`view`). Código canônico em [`../src/tcf/`](../src/tcf/). Estado vivo:
> [`../STATUS.md`](../STATUS.md).

## Comece aqui

Para quem usa JSON, o [guia de conversão e limites](reference/json-equivalence.md)
mostra como passar de registros a texto e voltar. Consulte também a
[comparação entre JSON, TCF e quick](../experiments/results/format1/README.md).

1. **[Tutorial: getting started](tutorials/getting-started.md)** ([pt-BR](tutorials/getting-started.pt-BR.md)).
   Cinco passos, do `pip install` até consultar sem descomprimir. É a porta de entrada.
2. **[Guia curto](../README.pypi.md)**, se você só quer o `encode`/`decode` em uma tela.
3. **[Os conceitos](theory/conceitos/INDEX.md)**, quando você quer entender o que viu sair:
   como ler um `.tcf` a olho, o que é uma nature, e por que a consulta é barata.
4. **[As receitas](how-to/)**, quando você já sabe usar e tem uma tarefa: encodar um CSV,
   ligar as naturezas, inspecionar a compressão, consultar sem descomprimir, obter o
   comportamento de pandas, SQL ou polars.
5. **[A referência](reference/)**, para consultar o contrato de uma chamada específica.

Em uma tela, o mínimo:

```python
from tcf import encode, decode, view

text = encode({"email": ["joao@gmail.com", "maria@gmail.com", "pedro@gmail.com"]})
table = decode(text)        # round-trip exato
v = view(text)              # consulta sem descomprimir
```

## Os capítulos

| capítulo | o que ele responde |
|---|---|
| [`tutorials/`](tutorials/) | *nunca usei o TCF*: o primeiro contato, em linha reta |
| [`how-to/`](how-to/) | *tenho uma tarefa*: uma receita por pergunta, com o custo medido |
| [`reference/`](reference/) | *qual é o contrato desta chamada*: [api](reference/api.md), [knobs do encode](reference/encode-knobs.md), [view lazy](reference/lazy-view.md), [SideOutputs](reference/side-outputs.md), [equivalência com JSON](reference/json-equivalence.md), [família bN](reference/familia-bn-bits.md) |
| [`algorithms/`](algorithms/) | *como o formato é por dentro*: [OBAT](algorithms/OBAT.md) (camada 1), [HCC](algorithms/HCC.md) (camada 2), [o formato](algorithms/TCF-format.md) |
| [`theory/conceitos/`](theory/conceitos/INDEX.md) | *o que é isso que eu estou vendo*: o degrau entre o tutorial e a especificação |
| [`theory/`](theory/) | *por que é assim*: os fundamentos, agrupados por assunto |
| [`adr/`](adr/) | *quem decidiu, e com que argumento*: as decisões arquiteturais |
| [`vocabulary.md`](vocabulary.md) | *que palavra usar*: o vocabulário controlado |

## Desenvolvimento

Consulte o [estado atual](../STATUS.md), o [plano de trabalho](../ROADMAP.md)
e o [guia de contribuição](../CONTRIBUTING.pt-BR.md). As notas de versão
ficam no [changelog](../CHANGELOG.md).

## Mapeamento Diataxis (nomes locais → quadrantes canônicos)

O TCF usa nomes de pasta próprios em vez dos rótulos canônicos da
[Diataxis](https://diataxis.fr/), por decisão registrada no
[ADR-0012](adr/0012-diataxis-naming-local.md). O mapeamento:

| pasta TCF | Diataxis |
|---|---|
| [`tutorials/`](tutorials/) | **Tutorial** |
| [`how-to/`](how-to/) | **How-to** |
| [`reference/`](reference/) e [`algorithms/`](algorithms/) | **Reference** |
| [`theory/`](theory/) | **Explanation** (não existe `explanation/`, e isso é deliberado) |
| [`adr/`](adr/), [`vocabulary.md`](vocabulary.md) | (extra) |

A convenção local será preservada: renomear quebraria muitos links em ADRs, READMEs e
notas. Para entrar, use a tabela dos capítulos acima.
