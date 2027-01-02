# MAP: TCF project wayfinding

> 1-pagina mapa visual. Se voce sabe O QUE quer, encontre AONDE aqui.
> Se nao sabe o que quer, comece em `STATUS.md`.

## Mapa de alto nivel

```
TCF/
├── AGENTS.md ............. guia canonico: regras, gates, convencoes
├── MAP.md ................ este arquivo
├── STATUS.md ............. ponto de entrada bibliografico
├── README.md, CHANGELOG.md
├── ROADMAP.md ........... o que fazer, para a série 1.x, 2.0 e projetos auxiliares
│
├── src/tcf/ .............. ALGORITMO CANONICO (M10 baseline; intocado sem aprovacao)
│   ├── core/online.py .... OBAT (canonical)
│   ├── obat_shape.py ..... OBAT shape-preserve hint (ADR-0011)
│   ├── composicional/syntax.py ... HCC M8.A
│   ├── composicional/hcc_seqrle.py ... HCC + seq-RLE near-identical (ADR-0011)
│   ├── auto_cadence.py ... detect_cadence (ADR-0008/0011)
│   ├── auto_min_len.py ... detect_min_len (ADR-0010, H-DA-11)
│   ├── column_features.py  ColumnFeatures + analyze_column (H-DA-11c)
│   ├── encoder.py, decoder.py .... API publica (pipeline delta-aware)
│   ├── hierarchical.py .......... codec #TCF1H (shredding blocos+counts; L2/L3; reusa L1)
│   ├── multi/ ................... encode/decode multi-coluna (core.py + dict_v2b.py; #TCF1M default, #TCF1R registros ADR-0049)
│   ├── schema.py ................. build_schema per-tabela (CORE)
│   ├── side_outputs.py ........... SideOutputs (efeito colateral opt-in)
│   ├── tipos_internos.py ......... FONTE ÚNICA das tabelas congeladas de slots (bool: 0=null,1=false,2=true; ADR-0037/0038)
│   ├── view.py .................. view lazy/consultavel read-only (A4, `from tcf import view`)
│   ├── natures/ .................. pre-tx por natureza (CPF/CNPJ/IP, ADR-0015)
│   ├── _core/detect.pyx .......... acelerador Cython opcional (ADR-0020)
│   └── __init__.py
│
├── src/llm_query/ ....... catálogo, projeção de contexto e avaliação de SQL
├── src/shaper/ .......... GADGET auxiliar (nao-core): sampler multidim.
│
├── scripts/ .............. FERRAMENTAS DE SUPORTE (nao e' TCF-CORE)
│   ├── dataset_reader.py . le os hubs SQLite (usado pelo shaper via sys.path)
│   ├── _paths.py ......... resolve storage via config
│   ├── setup_adult.py, setup_tpch.py
│   ├── bench_perf/ ....... ablation.py compara busca e implementação (scripts/bench_perf/README.md)
│   ├── benchmark_*.py
│   └── writers/
│
├── datasets/
│   ├── synthetic/ ........ CSVs pequenos no repo (D1-D17)
│   └── canonical/ ........ metadata only (dados fora do repo)
│
├── config/
│   └── storage.json ...... aponta pra <data_root>/
│
├── <data_root>/ .......... DADOS GRANDES (fora do repo)
│   └── interim/{adult-census,tpch-sf001}.db
│
├── docs/                  # mapeamento Diataxis local (ver ADR-0012)
│   ├── algorithms/ ....... specs canonicos (OBAT, HCC, TCF-format) [reference]
│   ├── adr/ .............. Architecture Decision Records
│   ├── theory/ ........... fundamentos teoricos [explanation]
│   ├── how-to/ ........... guias tarefa
│   ├── tutorials/ ........ passo a passo [tutorial]
│   ├── reference/ ........ API, knobs e view [reference]
│   ├── divulgacao/ ....... fonte de noticia datada + um diretorio por canal
│   └── vocabulary.md ..... termos controlados
│
├── experiments/lab/
│   ├── clean/EXP-NNN-*/ .. prototypes consolidados
│   └── dirty/
│       ├── notas/ ........ registries + <YYYY-MM>/ notas + diario/ + checkpoints/
│       └── <YYYY-MM>/<YYYY-MM-DD>/<lab>/ .. experimentos locais
│
├── tickets/ .............. ESTADO.md (gerado) e README.md (curadoria por tema)
└── tests/ ................ suíte pytest
```

## "Quero fazer X": onde olhar

| Quero... | Va para |
|---|---|
| Entender o projeto | `STATUS.md` -> aqui (`MAP.md`) -> `docs/algorithms/TCF-format.md` |
| **API pública do dev** (o que usar + dispatch de `encode`) | `docs/reference/api.md` (fonte única; `encode`/`decode` únicos; sem `encode_hierarchical`) |
| Saber o estado atual | `STATUS.md` |
| Investigar desempenho da `.9` | [Ticket-mestre](tickets/T-PERF-BORDAS-E-MODOS-09.md) e caderno dirty de diagnóstico em `experiments/lab/dirty/2026-09/2026-09-07/2026-09-07-0208-perf-diagnostico/` (local, fora do git; propostas e evidência exploratória) |
| Ver historico do dia | `experiments/lab/dirty/notas/diario/YYYY-MM-DD.md` |
| Retomar de uma pausa | ritual do `AGENTS.md` §8: `STATUS.md`, ticket-mestre do ciclo, checkpoint mais recente em `experiments/lab/dirty/notas/checkpoints/` (local) e último diário |
| Conferir cobertura de amostras e leitura de registros | [Shaper](src/shaper/README.md) · [test_shaper_codec.py](tests/test_shaper_codec.py) |
| Verificar a leitura de arquivos publicados | [Vetores do formato 1](datasets/samples/tcf1/) · [test_wire.py](tests/test_wire.py) |
| Adicionar/usar dataset real | `scripts/dataset_reader.py` + `src/shaper/` |
| Adicionar dataset sintetico | `datasets/synthetic/` + `README.md` la |
| Entender OBAT (tokenizer) | `docs/algorithms/OBAT.md` |
| Entender HCC (composicional) | `docs/algorithms/HCC.md` |
| **Portar o CORE pra C/Rust** (estruturas + fronteira CORE↔HOST) | `docs/algorithms/core-data-model.md` |
| Escolher opções de encode | [Parâmetros](docs/reference/encode-knobs.md) e [estratégias por camada](docs/theory/strategies/INDEX.md) |
| Consultar sem materializar tudo | [API de view](docs/reference/lazy-view.md) e [custo da consulta](docs/theory/conceitos/custo-da-consulta.md) |
| Entender tipos, naturezas e nulos | [Especificação e tipo](docs/theory/conceitos/spec-nao-e-tipo.md), [presença e ausência](docs/theory/tres-blocos/INDEX.md) e [JSON](docs/reference/json-equivalence.md) |
| Consultar hipóteses antes de propor uma direção | [Hipóteses](experiments/lab/dirty/notas/2026-05/roadmap-hipoteses.md) e [otimizações de formato](experiments/lab/dirty/notas/2026-05/futuras-otimizacoes-formato.md) |
| Publicar material de apresentação | [Divulgação](docs/divulgacao/README.md) |
| Entender uma decisao tomada | `docs/adr/` (numerada) ou `experiments/lab/dirty/notas/diario/` |
| Continuar um sub-experimento | `experiments/lab/dirty/<YYYY-MM>/<YYYY-MM-DD>/<lab>/<sub-exp>/README.md` |
| Comparar EXP-010 ao baseline | `experiments/lab/clean/EXP-010-*/report.md` |
| Format do .tcf | `docs/algorithms/TCF-format.md` |
| Convencao de header | `docs/algorithms/TCF-format.{pt-BR,en}.md` (#TCF1 default: carimbo em 100% do single-col, ADR-0034; discriminador de **10 valores**: `\n M R H` espaço `b n s B C`, com `s`/`C` decode-only; hex, escaping) + ADRs (0029/0031/0032/0033/0034/0036/0049) + **registry de chars** `experiments/lab/dirty/notas/2026-07/tcf8-header-char-registry.md` |
| Welding pra src/tcf | `experiments/lab/dirty/notas/2026-05/welding-plan.md` |
| Ideias futuras de formato | `experiments/lab/dirty/notas/2026-05/futuras-otimizacoes-formato.md` |
| Adicionar novo lab | `experiments/lab/dirty/<YYYY-MM>/<YYYY-MM-DD>/<YYYY-MM-DD-HHMM-name>/` (conv. §Naming AGENTS.md) |
| Adicionar EXP clean | `experiments/lab/clean/EXP-NNN-name/` |

## Pontos cegos (evitar confusao)

- [Contexto para SQL](src/llm_query/README.md) e [benchmark](scripts/bench_llm_query.py) ficam fora do pacote TCF.

## Experimentos

- [Índice dos experimentos publicados](INDEX.md) e [laboratórios clean](experiments/lab/clean/).
- [JSON, TCF e quick](experiments/results/format1/README.md) · [comparador](scripts/bench_perf/profiles.py) · [casos do Shaper](scripts/bench_perf/shaped_cases.py).
- [APIs e consultas](experiments/results/format1/api/README.md) · [protocolo](scripts/bench_perf/api/PLAN.md) · [execução e auditoria](scripts/bench_perf/api/run.py).
- [Cache, transmissão e vocabulário compartilhado](experiments/results/format1/reuse/README.md) · [protocolo](scripts/bench_perf/api/REUSE.md) · [projeções e treino](scripts/bench_perf/api/reuse.py) · [quadros independentes](scripts/bench_perf/api/reuse_frames.py).
- [Contrato do formato](docs/adr/0053-assinatura-publica.md) · [assinaturas](src/tcf/wire.py).
- [Critérios de evidência e convenções](AGENTS.md). O caderno `experiments/lab/dirty/`
  fica no disco local e contém os estudos em andamento.

## Manutenção

Atualize os pontos de entrada ao criar, mover ou remover uma área. Para localizar
experimentos individuais, use o [índice gerado](INDEX.md).
