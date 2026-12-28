# STATUS: TCF

**O estado VIGENTE.** Este arquivo diz o que É, não o que foi (invariante **I1** do
[`AGENTS.md`](AGENTS.md) §0: a superfície carrega só o presente). A história vive no **git**,
no [`CHANGELOG.md`](CHANGELOG.md), nos [ADRs](docs/adr/README.md) e no diário
(`experiments/lab/dirty/notas/diario/`).

## Agora

| | |
|---|---|
| **versão do pacote** | [`tcf-format` no PyPI](https://pypi.org/project/tcf-format/) · [versão do checkout](pyproject.toml) |
| **formato** | `#TCF1` · `#TCF1M` multi-col · `#TCF1R` registros (ADR-0049) · `#TCF1H` hierárquico · rota tipada · single-col |
| **contrato** | [formato 1.0 e API pública](docs/adr/0053-assinatura-publica.md) |
| **números vivos** | nos TESTES, não aqui: `pytest -q` |
| **gates** | `test_regression_v1_baseline.py` (D1-D9, D17a) + `test_real_world_snapshots.py`, os dois obrigatórios (§4) |

A superfície pública está **congelada por teste**: assinaturas de `encode`/`decode` e a lista
de exports em `tests/test_regression_v1_baseline.py`. Mudar exige re-pin deliberado.

## Em curso

O [roadmap](ROADMAP.md) separa melhorias compatíveis, experimentos de
desempenho e pesquisa de formatos. A fila está em [tickets](tickets/ESTADO.md).

## Onde achar o quê

| pergunta | fonte |
|---|---|
| o que mudou entre versões | [`CHANGELOG.md`](CHANGELOG.md) |
| por que se decidiu assim | [`docs/adr/README.md`](docs/adr/README.md) |
| o que está aberto | [`tickets/README.md`](tickets/README.md) |
| como usar | [`docs/`](docs/) · [`README.md`](README.md) |
| regras de trabalho | [`AGENTS.md`](AGENTS.md) (comece pela **§0**) |
| onde fica cada coisa | [`MAP.md`](MAP.md) |
| a narrativa de uma sessão | `experiments/lab/dirty/notas/diario/` (fora do git desde 22/08) |

## Escala de verificação (decisão de processo, vigente)

**E0** ingênuo · **E1** round-trip · **E2** assimetria · **E3** fail-loud barato ·
**E4** canonicidade · **E5** adulteração ("homem no meio").

Round-trip e simetria entre escrita e leitura são obrigatórios. A validação
de assinaturas e limites ocorre antes de expandir os dados. A API não
autentica arquivos. Consulte os [limites](docs/reference/api.md).

## TCF em um parágrafo

TCF codifica dados tabulares e aninhados em texto UTF-8. OBAT procura
fragmentos reutilizáveis e HCC representa suas combinações. A seleção por
coluna considera o custo no arquivo. O [ensaio de perfis](experiments/results/format1/README.md)
compara o padrão e a escrita experimental com JSON. O [piloto de APIs](experiments/results/format1/api/README.md)
inclui JSON colunar, gzip, consultas e custos por requisição.

## Datasets ativos

### Canonical (`datasets/canonical/`, metadata+sample no git, dados reais fora do repo)
| Dataset | Tipo | Volume | Nota |
|---|---|---|---|
| adult-census | real (UCI) | 48842 | single-table mixed |
| tpch-sf001 | gerado (DuckDB) | 60k lineitem | SF=0.01, 8 tabelas FK |
| tpch-sf01 | gerado (DuckDB) | 600k lineitem | SF=0.1, ~866k total |
| online-retail | real (UCI) | 541909 | free-text Description, .99 prices |
| beijing-pm25 | real (UCI) | 43824 | Sensores com decimais e nulos. Tabela `beijing_pm25` verificada pelo Shaper no [piloto de APIs](experiments/results/format1/api/README.md). |
| wine-quality | real (UCI) | 6497 | features quimicas decimais |
| ibge-municipios | real (IBGE) | 5571 | BR, categoria hierarquica acentuada |
| br-identidades | **sintetico** | 600k | CPF+CNPJ validos, geografia IBGE; vies declarado |
| receita-cnpj | **real non-PII** | 200k | CNPJ Receita; nature CNPJ 40.9% real |

> Gaps de cobertura + roadmap em memoria `project-dataset-coverage-map`
> (free-text longo, IP/UUID, monetary-string, >1M linhas).
>

### Synthetic (`datasets/synthetic/`):

### Core TCF (D1-D9): controle algoritmo
Padrões estruturais de afixos e composição cobertos pelos
[testes de regressão](tests/test_regression_v1_baseline.py).

### ERP/CRM tipos (D10-D15): variety (stress de tipos, nao guia)
Formatos misturados artificialmente: uteis pra entender limites,
nao guia de evolucao (cf. diretriz dados-realistas).

### Incremental T01 (D11a-m): realistic
- `D11a-datas-dia.csv` (12 linhas): sequencial maio-junho 2026 [day]
- `D11b-datas-borda.csv` (14 linhas): bordas mes/ano + Feb 29 [day]
- `D11c-datas-mensal.csv` (13 linhas): fatura mensal dia 5 [day]
- `D11d-datetime-min.csv` (13 linhas): heartbeat top-of-minute [second]
- `D11e-datetime-mensal.csv` (13 linhas): fatura mensal datetime (datas+9h) [second]
- `D11f-datetime-ms.csv` (13 linhas): cadencia 1s [ms]
- `D11g-datetime-us.csv` (13 linhas): cadencia 1ms (multi-char) [us]
- `D11h-datetime-ns.csv` (13 linhas): cadencia 1us (multi-char) [ns]
- `D11i-datas-mensal-com-correcao.csv` (7 linhas): mensal com day corrections (multi-position)
- `D11j-datetime-tz-Z.csv` (13 linhas): minute cadence, tz constante `Z` [second+tz]
- `D11k-datetime-tz-offset.csv` (13 linhas): minute cadence, tz constante `-03:00`
- `D11m-datetime-tz-variavel.csv` (6 linhas): multiplas zonas (-03/+00/+02), mesma UTC absoluta

---

## Tickets

**Fonte unica: [`tickets/README.md`](tickets/README.md)**, o indice e' reconciliado
contra o `status:` de cada arquivo, que e' quem manda.

## Experimentos publicados

Cada experimento tem README e relatório próprios em
[`experiments/lab/clean/`](experiments/lab/clean/); o índice da pasta lista todos.
Os números vivem lá e nos testes, não nesta página.

## Discipline de manutencao

Este arquivo deve ser **atualizado**:
- Ao fechar sub-experimento (status table)
- Ao tomar decisao estrutural (estrutura de pastas, ticket aberto/fechado)
- Ao mudar foco de natureza (T01 -> T02 etc.)

Se editar, lembrar: **status absoluto, nao incremental**. Substituir
o que mudou, manter o resto coerente.
