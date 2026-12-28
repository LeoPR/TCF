# Medição de desempenho do TCF

[Comparativo de JSON, TCF e quick com o Shaper](../../experiments/results/format1/README.md)

Para requisições avulsas, paginação, volume e consultas, veja o
[protocolo de APIs](api/PLAN.md). O [relatório com instruções de execução](../../experiments/results/format1/api/README.md)
separa escrita, leitura, aceleração, gzip, servidor local e simulação de rede.

Para servir várias projeções da mesma tabela ou páginas novas com
vocabulário semelhante, veja o [plano de reutilização](api/REUSE.md) e
os [resultados de cache e transporte](../../experiments/results/format1/reuse/README.md).


## Comparar algoritmo e implementação

Na raiz, com o pacote local instalado, escolha um diretório novo para cada rodada.

```bash
python -m scripts.bench_perf.ablation --out tmp/ablation
```

Abra `tmp/ablation/outputs/INDEX.md`. Cada linha liga a entrada ao texto TCF
e ao JSON reconstruído. `medidas.json` contém fonte, ambiente e amostras.
A execução é serial, com entradas em memória. A instrumentação que conta
chamadas roda separada das cronometragens de escrita e leitura.

| Pergunta | O que manter fixo | O que comparar |
|---|---|---|
| A sequência compensa? | Dados e detector | `padrao` e `sem_seq` nos IDs em ordem e na permutação dos mesmos IDs |
| Quanto custa buscar outra representação? | Tabela mista e detector | `padrao` e `sem_disputa`. Conte reentradas do OBAT e HCC e confira também o tamanho final. |
| O que continua ativo? | Dados e detector | `sem_opcionais` desliga as três opções de `PipelineConfig`. O OBAT e o HCC base continuam trabalhando. |
| Quanto muda o código que executa a busca? | Entrada, ordem e política | Python e Cython no detector do HCC, quando compilado. A saída precisa ser idêntica. |

A coluna pré-análise soma chamadas à análise, à escolha do mínimo e à detecção
de cadência. Cada candidato pode acionar o pipeline. As amostras usam até 100
registros por CSV. D16b favorece sequências, D17a mistura colunas, Online Retail
e TPC-H exercitam texto. Esses exemplos isolam mecanismos. Para sustentar um
ganho em produção, repita com a distribuição da aplicação e observe a dispersão.

## Medição por campanha

O runner mede desde os dados materializados até o texto completo. A leitura
do disco é medida à parte. A metodologia usa múltiplas invocações para estimar
variação, seguindo Georges, Buytaert e Eeckhout (OOPSLA 2007) e Kalibera e
Jones (ISMM 2013).

### Validade e estabilidade térmica

| campo do `run.json` | o que é | quem bloqueia |
|---|---|---|
| **`status`** | **validade de dados**: `completo` (tudo registrado, zero rt-quebrado/erro, zero obrigatório-falho) ou `parcial` | **bloqueia** a comparação (evidência inválida) |
| **`runner_thermal_status`** | **estabilidade do ambiente**: `estavel` ou `termicamente-suspeito` (gate intra-run) | **só avisa**, first-order tolera; `--strict-thermal` bloqueia |

> Decisão (parecer 2340 §1): o térmico é AVISO, não veredito. Um run `completo` +
> `termicamente-suspeito` é **comparável** (a análise ENTRE-runs, piloto, é que adjudica a
> reprodutibilidade, não o gate intra-run). Ver `experiments/results/evidencia-0.8/perf-baseline/`.
>
> O comparador bloqueia pelo primeiro campo, avisa no segundo e imprime a
> `nota_adjudicacao` da rodada, em vez de reinterpretar o gate térmico.

## Como rodar uma campanha

Execute a partir de `scripts/` com o ambiente do projeto ativo.

```
# Afinidade e prioridade são manuais e ficam fora do registro do runner.
python -m bench_perf.runner --plan nucleo --out <run>.jsonl
#   --probative     : fail-closed (aborta se árvore suja / cython ausente; exit≠0 se dados != completo)
#   --strict-thermal: com --probative, exige também estabilidade térmica
#   --plan {nucleo,campanha,smoke} : cadência (núcleo=barato recorrente; campanha=caro 1x; smoke=instrumento)
#   --smoke         : escala mínima (R<=100; B4 em R=200); sem --smoke o plano usa as escalas da matriz
#   --only B1,B2    : sub-conjunto por bloco (sem plano)
#   --resume        : continua um JSONL parcial (mesmo git+matriz)

# COMPARAÇÃO: os dois lados na mesma máquina e na mesma sessão térmica
python -m bench_perf.compare <baseline>.jsonl <candidato>.jsonl
#   veredito pela razão caso ÷ referência dentro de cada rodada (a máquina cancela);
#   pareia primeiro pela cauda idêntica, depois recua para fonte/forma/escala/compressão
#   (`pareamento` em cada linha, `pareamento_por_dados` no resumo); rodada sem referência
#   usa o fator dos calibradores. Cada delta vira MELHOR/PIOR/IGUAL/RUIDO pelo maior
#   entre os MDEs do caso e da referência e os pisos de ruído das duas rodadas.
#   BLOQUEIA por: matriz/plano/intenção divergentes OU validade != completo.
#   Térmico só avisa (--strict-thermal bloqueia). --dev rebaixa tudo p/ aviso.
python -m bench_perf.compare --self <run>.jsonl    # auto-teste: toda célula com veredito sai IGUAL, fator 1.0
```

## Comparar revisões

Use a mesma máquina, sessão térmica, matriz, plano, ordem e intenção. Confira
o [snapshot de referência](../../experiments/results/evidencia-0.8/perf-baseline/)
e os critérios do [plano de desempenho](../../tickets/T-PERF-BORDAS-E-MODOS-09.md).
O comparador verifica os identificadores do plano e da intenção.

### Por que a normalização é pela referência

Os calibradores exercitam aritmética, hash e alocação. Esses custos podem
variar de forma diferente da construção de strings e dicionários. Dividir
o tempo do caso pelo da referência na mesma rodada reduz esse viés.

## Componentes

| módulo | papel |
|---|---|
| `runner.py` | orquestra: manifest → calibradores → casos → resumo (`run.json`). `avaliar_rodada()` = decisão de status PURA (testável). |
| `compare.py` | join por `case_id` + razão caso ÷ referência dentro da rodada (calibrador só sem referência) + veredito sinal-vs-ruído. `_adj()` lê validade/térmico robusto ao schema. |
| `plans.py` + `plans/*.json` | cadências versionadas (predicado sobre `cases.json`, pinado por `cases_sha256`). Duas rodadas só comparam com mesmo plano+intenção. |
| `cases.py` + `cases.json` | matriz-mestra congelada (142 células; regra R2, não editar por cadência). |
| `calibrators.py` | C1/C2/C3 (aritmética/hash/alloc), normalização cross-máquina + sentinela de drift. |
| `probes.py` | medição (samples_ns, tiers, MDE, CV). `synth.py` = gerador determinístico. |
| `pivot.py` · `layers.py` · `compress.py` · `crosscompat.py` · `manifest.py` · `natures_9.py` | gates (G1/G2/…), atribuição por-camada, níveis de compressão, alertas cross-compat, freeze, naturezas. |
| `tests/test_contrato.py` | testes de contrato (planos, `avaliar_rodada`, comparador, compat de schema). |

## Schema do `run.json` = `perf-baseline-09/run-v3`

`status` · `runner_thermal_status` · `manifest` (git/cython/plataforma/`cases_sha256`) ·
`calibradores` (C1/C2/C3) · `drift` · `plano` (id/sha/intenção) · `contagem` · `nota_adjudicacao`.
Compat: `_adj()` no comparador lê `run-v2` antigo (`status='termicamente-reprovado'` → validade
`completo` + térmico `suspeito`).

## O pin da matriz

Cada plano carrega `pin_cases_sha256`, o SHA-256 do **conteúdo canonizado** de `cases.json`
(parse, `sort_keys`, separadores fixos), e o runner com `--plan` aborta com código 4 quando o
arquivo não bate com o pin, com ou sem `--probative`. Mudar um **caso** pede re-pin dos três
planos no mesmo commit; reindentar ou reordenar chave, não. O teste de contrato confere o pin do
`nucleo` contra o próprio arquivo, e roda na suíte principal por
`tests/test_bench_perf_contrato.py`.

O manifesto separa o hash de conteúdo (`cases_sha256`) do hash do arquivo
(`cases_sha256_bytes`).

## Comparabilidade

- `ordenar_vizinho` aproxima caso e referência por fonte, forma, escala e
  compressão para reduzir a deriva entre medições. Compare rodadas com a
  mesma ordem registrada em `run.json`.
- O comparador tenta o pareamento estrito primeiro. Quando a referência
  não tem controles específicos de TCF, usa os parâmetros dos dados.
  Sem referência, recorre aos calibradores.
- `adult-real` e `lineitem-real` exigem o hub local. Sem a fonte, o caso
  fica pendente. O hash `dado_sha256` identifica o conteúdo materializado.
  Os presets `adult-20k` e `lineitem-20k` são sintéticos.
- Texto divergente sob instrumentação ou entre implementações invalida
  a comparação, assim como uma falha na reconstrução dos dados.
