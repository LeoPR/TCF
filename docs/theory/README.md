# docs/theory: teoria e hipóteses do TCF

Para decisões vigentes, consulte os [ADRs](../adr/README.md).
O [roadmap](../../ROADMAP.md) reúne as frentes de investigação.

O [mapa de estratégias](strategies/INDEX.md) liga cada etapa do encoder ao
código. O [manual](../README.md) reúne as especificações e referências da API.

## As pastas

| pasta | o assunto |
|---|---|
| [`conceitos/`](conceitos/) | o degrau entre o tutorial e a especificacao: o que o `0.8` **faz** |
| [`comparacao/`](comparacao/) | o que o nucleo compara, e como |
| [`desempenho/`](desempenho/) | os vetores alem de bytes: memoria, latencia, nucleo compilado |
| [`estrutura/`](estrutura/) | padroes estruturais e estudos de estrutura de dados |
| [`marcadores/`](marcadores/) | a sintaxe e o custo dos marcadores no wire |
| [`strategies/`](strategies/) | transformações, alternativas avaliadas e controles de execução |
| [`tipos-e-naturezas/`](tipos-e-naturezas/) | pre-tx pela natureza do dado |
| [`tres-blocos/`](tres-blocos/) | presenca, nulo e ausencia: a particao e o vocabulario |

## conceitos/

O [guia de conceitos](conceitos/INDEX.md) explica como ler o formato, interpretar
uma especificação de coluna e avaliar o custo de consultas.

## comparacao/

O eixo do que significa duas coisas serem parecidas.

- [duas-similaridades-igualdade-e-proximidade.md](comparacao/duas-similaridades-igualdade-e-proximidade.md):
  como a repetição exata e os deltas competem em colunas cíclicas.
- [comparacao-modular-camadas.md](comparacao/comparacao-modular-camadas.md):
  comparacao modular (delta, estrutural, aproximado) ortogonal ao TCF-CORE

## desempenho/

Compressao nao e' o unico eixo, e este grupo guarda os outros.

- [perspectiva-triplice-e-pre-tx.md](desempenho/perspectiva-triplice-e-pre-tx.md):
  A perspectiva triplice (compressao, memoria, latencia) e a analise
  critica das 3 estrategias de evolucao. Ancorado no [ADR-0002](../adr/0002-vertice-triplice-restricao.md)
- [vetores-de-comparacao-alem-de-bytes.md](desempenho/vetores-de-comparacao-alem-de-bytes.md):
  velocidade, memoria, streaming, latencia
- [onde-a-view-ganha.md](desempenho/onde-a-view-ganha.md):
  o custo medido da `view` por operacao e por modo de coluna, e por que o encadeamento nao
  reduz o que vem depois. Estava dentro da reference, e nao e' contrato: e' medicao
- [h-perf-06-exploration.md](desempenho/h-perf-06-exploration.md):
  estudo do nucleo compilado (Cython, Rust). A hipotese original foi **desconfirmada** por
  profiling real: o gargalo e' o `_detect_compositions` do HCC, nao o lcp/lcs

## estrutura/

Estudos de estrutura, do no' template ao indice de padroes.

- [no-funcional-marca-e-troca.md](estrutura/no-funcional-marca-e-troca.md):
  template node com slot (caso D9). Nao implementado, registrado para estudo
- [patricia-trie-exploration.md](estrutura/patricia-trie-exploration.md):
  viabilidade da Patricia trie no OBAT (H-TH-02). Decisao: v1.0 mantem hash trigrama, a
  Patricia fica como candidata v2.0
- [schema-gadget-design.md](estrutura/schema-gadget-design.md):
  design do gadget de schema e qualidade (T-RECOVER-SCHEMA-MULTI-TABLE)

## marcadores/

A sintaxe do wire: o que cada marcador custa, e o que ele pode significar.

- [marcadores-multiplo-proposito.md](marcadores/marcadores-multiplo-proposito.md):
  o composicional `~` e `,`, que e' a fundacao do HCC
- [2026-05-11-marcadores-compactos.md](marcadores/2026-05-11-marcadores-compactos.md):
  marcadores compactos e inferidos
- [2026-05-11-custo-de-marcadores.md](marcadores/2026-05-11-custo-de-marcadores.md):
  o custo algebrico de marcadores, refs e indices
- [quebra-de-linha-como-marcador.md](marcadores/quebra-de-linha-como-marcador.md):
  quebras como marcadores deduziveis

## tipos-e-naturezas/

O pre-tx pela natureza do dado, e o que a spec pode ou nao mandar.

- [data-natures-taxonomy.md](tipos-e-naturezas/data-natures-taxonomy.md):
  A taxonomia das 8 naturezas comportamentais (incremental, templated,
  enumerated, checked, composite, hierarchical, lossy-recoverable, high-entropy), que
  operacionaliza a Estrategia 1.A
- [tipos-o-caminho-do-dado-ate-o-tcf.md](tipos-e-naturezas/tipos-o-caminho-do-dado-ate-o-tcf.md):
  o eixo do CAMINHO (as 9 fronteiras entre a fonte e o TCF), complementar ao eixo
  COMPORTAMENTAL da taxonomia
- [spec-orienta-nao-manda-triagem.md](tipos-e-naturezas/spec-orienta-nao-manda-triagem.md):
  A triagem do que e' nucleo generico contra o que e' dica de spec, com o
  corpus ditando o default. Distribui os itens entre `.8`, `.9` e `2.0`
- [float-e-variantes-consolidado.md](tipos-e-naturezas/float-e-variantes-consolidado.md):
  o tipo `float` no `#TCF.8`: o que fecha, e as variantes que mexem na grafia (lossless) ou
  no valor (loss). O formato segue lossless-puro

## tres-blocos/

Presenca, nulo e ausencia. Por que o wire distingue tres estados por celula, e como se
pergunta por cada um.

- [INDEX.md](tres-blocos/INDEX.md): o mapa, mais o quickuse das cinco perguntas
- as notas cobrem a particao e as oito unioes, os termos firmados, o que nao serve,
  o lift duplo e o mimetismo com Mongo, Postgres, Arrow, polars e R
