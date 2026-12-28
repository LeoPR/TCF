# TCF · Roadmap

[Estado atual](STATUS.md) · [Contrato do arquivo](docs/adr/0053-assinatura-publica.md) ·
[Fila de trabalho](tickets/README.md) · [Resultados](experiments/results/format1/README.md)

## Formato 1.0

`#TCF1` fixa as operações que um leitor precisa entender. O processador pode
evoluir até a série 2.x emitindo o mesmo formato. Cada mudança deve responder
a uma pergunta concreta. Um leitor 1.0 consegue reconstruir os dados com a
mesma semântica? Se a resposta for negativa, abrir uma decisão de formato antes
de implementar a nova representação.

### Critérios de entrega

- Verificar as assinaturas na wheel instalada. O leitor rejeita versões
  numéricas desconhecidas, inclusive quando o prefixo coincide com a versão atual.
- Manter os dois conjuntos de regressão, reconstrução tipada, limites, casos
  adversariais e equivalência Python/Cython. Usar o Shaper para testes de volume.
- Divulgar a [conversão dos arquivos de controle](docs/reference/json-equivalence.md#arquivos-de-controle).
  Atualizar leitores antes de distribuir arquivos a outros consumidores.
- Conferir a versão do pacote, exemplos, links e resultados antes de publicar.

## Prioridades do processador 1.x

| Ordem | Trabalho | Como decidir |
|---|---|---|
| 1 | Reduzir o custo de leitura de literais e colunas tipadas em `quick` | Comparar leitura completa com JSON e TCF, incluindo Adult, onde o protótipo perde para o padrão. Exigir os mesmos limites e tipos. |
| 2 | Investigar o custo de busca em texto com muitos valores distintos | Perfilar Online Retail, separar OBAT, HCC e transposição. Comparar atalhos de busca com o mesmo código sem atalho e medir o custo em tamanho. |
| 3 | Medir a contribuição de cada etapa | Cronometrar o controle de JSON colunar, incluindo transposição nas duas pontas. Isolar literal e RLE adjacente. Variar ordem, semente, cardinalidade e correlação. |
| 4 | Decidir se `quick` vira uma opção pública | Validar dados independentes, nulos, misturas, entradas inelegíveis, memória de pico e latência de cauda. Definir recusa ou retorno ao padrão e medir o custo dessa decisão. |
| 5 | Fortalcer consultas e limites | Orçamento global opcional, projeção com validação, contagem por grupos e recorte sem expansão. Exigir equivalência com a leitura completa. |

O [ticket de desempenho](tickets/T-PERF-BORDAS-E-MODOS-09.md#quick) reúne
os critérios do perfil. O [comparador](scripts/bench_perf/profiles.py)
mede a política de escrita com o mesmo leitor. O [piloto de APIs](experiments/results/format1/api/README.md)
mede séries de páginas por fonte, inclui JSON colunar e separa o custo de
escrita do de leitura. Usar esse controle ao avaliar o leitor de `quick`.
Validar em novas fontes e com concorrência antes de definir um perfil público.

### Perfis e objetivos

Meça escrita, leitura, memória de pico, latência até o primeiro resultado e
tamanho final separadamente. Compare uma escrita para muitas leituras com uma
escrita por requisição, incluindo custo de transporte quando aplicável.
Use o [estudo de perfis](tickets/T-STUDY-USE-PROFILES.md) para escolher cargas.

- **Padrão** continua a comparar representações por coluna.
- **Quick** explora busca limitada, com o custo da decisão incluído no tempo.
- **Memória limitada** precisa de orçamento mensurável e comportamento explícito ao excedê-lo.
- **Baixa latência** precisa de uma medição até o primeiro resultado utilizável.
- **Compressão máxima** precisa demonstrar ganho em fontes independentes por unidade de CPU.

Os três últimos são objetivos de pesquisa. Evitar nomes de API antes de
mostrar que as opções cobrem necessidades diferentes. Separar ganho algorítmico
na mesma linguagem de ganho de implementação no mesmo algoritmo.

### Outras melhorias compatíveis

- [Consultas e recortes](tickets/T-CODE-VIEW-SUBTCF-RECORTE.md) usam a menor
  evidência suficiente. Conferir projeções, valores nulos e posições com a
  leitura completa. Estudar índices derivados antes de persistir metadados.
- [Reutilizar colunas prontas](experiments/results/format1/reuse/README.md)
  mantém a resposta autossuficiente. Avaliar custo de atualização, ordens de
  campos, permissões por linha e tempo de leitura frente ao JSON colunar.
- Medir o ganho adicional de filtros por domínio, bN em tabelas, dicionários e
  divisão estrutural. Usar pelo menos duas fontes adequadas por filtro. As
  representações novas seguem a decisão de formato.
- Consolidar testes duplicados pela falha que detectam. Preservar casos de
  fronteira que não aparecem em dados comuns, incluindo referências, escapes,
  contagens, expansão e nomes ambíguos.

## Processador 2.0 e pesquisa

| Frente | Experimento decisivo |
|---|---|
| Fluxo incremental | Medir primeiro lote, buffers e cópias. Tratar como problema de formato qualquer enquadramento novo exigido pelo leitor. |
| [Paralelismo](tickets/T-CODE-PARALLEL-BUDGET.md) | Limitar trabalhadores por chamada e processo, medir saturação, cancelamento e pico. Verificar equivalência determinística. |
| Backends nativos e WebAssembly | Comparar Python, Cython e protótipos com o mesmo algoritmo, dados e saídas. Incluir a travessia entre linguagens. |
| Armazenamento e transporte | Medir append, índices derivados, projeção, Parquet e compressão externa em cenários distintos. |
| Dicionário entre sessões por assunto (B1) | [Separar conteúdo pronto de contexto compartilhado](experiments/results/format1/reuse/README.md). Medir tokens congelados do OBAT em tráfego temporal, incluindo treino, expiração, faltas por cliente e isolamento. Comparar com Zstandard treinado dos dois lados. |

## Projetos auxiliares

[Shaper](src/shaper/README.md) controla volume, sorteio, dimensão e estratos.
Acompanhar cobertura de pares de campos em amostras independentes.
[LLM → SQL](src/llm_query/README.md) avalia o menor contexto suficiente para
uma pergunta e o menor modelo que mantém a correção da consulta, usando
metadados por padrão. O diagnóstico multitabular fica em `scripts/schema_gadget/`.
Esses projetos evoluem fora do pacote TCF.

Para investir em uma hipótese, consulte os [registros de algoritmos](experiments/lab/dirty/notas/2026-05/roadmap-hipoteses.md)
e de [formato](experiments/lab/dirty/notas/2026-05/futuras-otimizacoes-formato.md).
