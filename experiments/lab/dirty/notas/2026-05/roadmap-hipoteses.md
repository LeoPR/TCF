# Roadmap de hipoteses: TCF v0.6 (cross-lab)

**Criado**: 2026-05-17

`[VERIFICAR: 2026-08-18]`, revisar status de cada hipotese aberta:
ainda relevante? testada? promovida pra ADR? Atualizar tabela.
**Proposito**: registro **central** de toda hipotese identificada nos
dirty labs. Nenhuma e' descartada. Cada uma e' candidata a:
1. Teste isolado em dirty lab proprio (ablacao)
2. Mistura controlada em dirty lab de combinacao (apos isoladas)
3. Inclusao no prototipo clean (resistencia + escala)

**Regra**: hipotese descoberta durante experimento de outra natureza
e' **registrada aqui** (nao misturada no experimento corrente). Apos
fechamento de pacote, decide-se ordem de exploracao isolada/combinada.

## Convencao de status

Frente exploratória vinculada a H-PERF-06, H-PROFILE-01, H-ENCODE-DEADLINE-01 e H-13-03:
[diagnóstico de desempenho](../../2026-09/2026-09-07/2026-09-07-0208-perf-diagnostico/README.md).
Propostas locais e contra-provas nesse caderno; nenhum status dessas hipóteses é alterado
por observação estática, e nenhuma tentativa foi promovida a clean.

- `aberta`: identificada, ainda nao testada
- `em-exp`: sub-exp ativo testando
- `confirmada-empirica`: validada empiricamente em datasets
  testados (NAO implica generalizacao); ref ao lab/sub-exp
- `confirmada-conceitual`: alem do empirico, passou revisao
  conceitual (ressalvas explicitas)
- `refutada`: testada e nao funciona (motivo + ref)
- `refutada-parcial`: funciona em alguns cenarios, falha em outros
- `refutada-real-world`: funciona em sintetico mas NAO generaliza
  pra real-world (introduzido 2026-05-21 apos Pacote 2)
- `refutada-real-world-por-ausencia-de-corpus`: funciona em sintetico e o
  mecanismo esta' CERTO, mas o REGIME que ele ataca nao existe nos dados reais
  disponiveis (introduzido 2026-08-09, EXP-017: nenhuma coluna de data do corpus
  tem cadencia mensal). **Distinto de `refutada-real-world`**: la' o mecanismo nao
  generaliza; aqui nao ha' o que medir. Acao: buscar/registrar o corpus faltante,
  nao descartar a hipotese
- `adiada`: fora de escopo do momento, retomar depois
- `absorvida`: incorporada em hipotese maior
- `subsumida`: coberta por outra hipotese mais geral
- `welded`: implementada em src/tcf canonical (referencia ADR)

## Convencao de evidencia (introduzida 2026-05-21)

Apos revisao conceitual (ver `2026-05-21-0138-revisao-conceitual.md`),
toda hipotese **confirmada-empirica** deve carregar 3 campos
adicionais:

- **`evidencia_realworld`**: "Adult-1k/5k", "TPC-H-customer-5k",
  "lineitem-60k", "(none, so sinteticos)", "(via pipeline EXP-XXX)"
- **`n_datasets_diversos`**: numero de datasets de fontes diferentes
  (sinteticos contam separado de reais)
- **`confianca`**: `Alta` | `Media` | `Baixa` | `A-revalidar`

Tabela resumida em `2026-05-21-0138-revisao-conceitual.md` (categoria
A/B/C). Re-validacao urgente: H-DA-01, H-DA-06, H-DA-10 (categoria B).

## Disclaimer importante: empirico vs conceitual

Hipoteses marcadas `confirmada-empirica` foram validadas nos
**datasets testados**. Generalizacao pra outros dados **nao e'
automatica**.

Datasets D11a-h foram **construidos** pra testar cadencia (sintese,
nao realidade). Resultados confirmando "ganho em cadencia" podem
refletir o teste, nao a realidade.

Datasets D16a-c foram **criados** pra este lab. Pequena amostra,
nao representam todo o universo de IDs numericos.

**Caso documentado de nao-generalizacao** (2026-05-21):
Pacote 2 (escape deduction H-ED-01..04) deu 15.7% em D11a-h
sinteticos mas apenas 0.13-1.13% em real-world (Adult Census +
TPC-H). Fechado `CLOSED-INSUFFICIENT-GAIN`. Confirma necessidade
de testar SEMPRE em real-world antes de declarar generalizacao.

**Revisao conceitual feita 2026-05-21**: ver
[`2026-05-21-0138-revisao-conceitual.md`](2026-05-21-0138-revisao-conceitual.md)
pra classificacao A/B/C de todas as hipoteses confirmada-empirica.

---

## Pacote 1: Delta-aware (lab `2026-05-17-OBAT-delta-aware`)

**Status do pacote**: cobertura empirica inicial completa (8 sub-exps).
**Revisao conceitual pendente**: generalizacao pra dados real-world
nao testada.

Foco: redutir bytes quando ha' cadencia regular detectavel
(datas como exemplo).

| ID | Hipotese | Status | Onde | Ressalvas conceituais |
|---|---|---|---|---|
| H-DA-01 | OBAT esta quase pronto (quebra ja' isola variacao; HCC sozinho agrupa) | **confirmada-empirica-marginal** -22.2% sint; -1.36% real (16.3x reducao); SELETIVAMENTE potente em colunas com cadencia (c_custkey -92%, c_name -44%) | `02-hcc-sozinho-rle-near-identical/result.md` + `2026-05-21-revalidacao-categoria-B/02-h-da-01-hcc-seqrle-realworld/result.md` | Confianca: A-revalidar. Real-world weighted 1.36% < 5% threshold, MAS ja' welded em EXP-010 + ativacao via auto-detect (gating via H-DA-09b-v2) |
| H-DA-02 | Pre-stage pode gerar dica generica (sem nomear tipo) que calibra OBAT | **subsumida** em H-DA-07 (nao testada isoladamente) | n/a | Sub-hipotese de H-DA-07, nao validada como pergunta separada |
| H-DA-03 | OBAT pode fazer comparacao relativa (`+N` abstrato) sem nomear unidade | **subsumida** em H-DA-07 (nao testada isoladamente) | n/a | Idem |
| H-DA-04 | Recuperacao apos transicao de cardinalidade (`\\9` → `\\10`) | **refutada-parcial** (so' com refs ao redor; sem refs ja' funciona) | `03-cadence-break-recovery/result.md` + refinamento em `05-numeric-ids-h-da-06/result.md` (D16a) | Conclusao deriva de auditoria; nao de implementacao completa |
| H-DA-05 | Linhas pos-transicao podem formar novo run se OBAT mantiver alinhamento | **absorvida** em H-DA-07 | confirmada via H-DA-07 | n/a |
| H-DA-06 | Outros tipos de delta (numerico IDs, signed, step != 1) | **subsumida em H-DA-09b-v2** (welded ADR-0008); cobertura 87.5% das numeric+high-card real-world | `05-numeric-ids-h-da-06/result.md` + `2026-05-21-revalidacao-categoria-B/01-h-da-06-subsumida-em-09b-v2/result.md` | Confianca: Alta (subsumida). H-DA-09b-v2 captura colunas-alvo de H-DA-06 em real-world via regra 2 (numeric+cardinality > 0.5) |
| H-DA-07 | OBAT shape-preserve via dica generica | **CONFIRMADA real-world** (revalidada 2026-05-22, T-REVAL-H-DA-07): gating detect_cadence preserva neutralidade em 62/66 cols real-world; 2 wins enormes (c_name -98.19%, D9 -48.03%), 2 losses pequenas (l_extendedprice +0.65%, c_acctbal +0.20%); welded canonical via Pacote 1 ADR-0011 | `04-...` + `06-...` + `2026-05-22-h-da-07-shape-preserve-revalidacao/01-medicao-on-off/` | Confianca: **Alta**. Welded canonical em src/tcf via Pacote 1 (ADR-0011). Gating funciona corretamente em real-world |
| H-DA-08 | Detector que aceita per-run delta encoding | **refutada** (9 bytes total) | `07-per-run-delta-audit/result.md` | Audit em datasets D11+D16 apenas; outros datasets podem ter perfil diferente |
| H-DA-09 | Pre-stage infere hint automaticamente (always-on) | **refutada** | `06-auto-hint-regression-D1-D9/result.md` | "Always-on" e' a forma mais ingenua; refuta especificamente essa forma |
| H-DA-09b | Auto-detect cadencia via heuristica (length uniformity, LCP stability) | **confirmada-empirica** (-18% total em 20 datasets vs always-on -5.5%) | `09-auto-detect-cadence-heuristic/result.md` | 18/20 acertos; perdeu -14B em D1 e -20B em D11b (lengths variavel). Threshold 0.7 e' arbitrario. |
| H-DA-09b-v2 | Refino real-world: regra adicional numeric+high-cardinality | **CONFIRMADA** (real-world -5.6% adicional, -135,638B em Adult+TPC-H) | `2026-05-19-h-da-09b-refino-real-world/` + ADR-0008 | RT 12/12 OK; captura 12/12 HELP (era 4/12); zero regressao multi-camada |
| H-DA-09c | Tunar threshold da heuristica (0.5..0.8) | **refutada** 2026-05-23: thr 0.7 ja' otimo (0.5/0.6 dao -3.06% regressao real-world; 0.8 idêntico) | `2026-05-23-h-da-09c-d-e-refinos-cadence/01-h-da-09c-threshold/` | T-EXP-H-DA-09c-d-e NO-GO |
| H-RW-05 | Encode tem complexidade quadratica O(N²) | **CONFIRMADA na pratica** (lineitem full 60175 = 21.3min real vs 18.5min estimado, +15%) | EXP-014 + EXP-014 run_full.py (2026-05-20) | RT OK, ratio 89%, 21.2ms/k rows. Mitigacao via ADR-0009. |
| H-PERF-01 | `_melhor_pref` + `_melhor_suf` dominam tempo (>60%) | **confirmada-empirica** (74% em lineitem 5k) | `2026-05-19-obat-perf-optimization/01-profile-baseline/` | cProfile mostrou 191.6s/258.6s. 29M chamadas `lcp_len`/`lcs_len`. 216M `len()` calls. |
| H-PERF-01b | HCC `_detect_compositions` e' o 2o hotspot (>20%) | **confirmada-empirica** (24% em lineitem 5k) | mesmo profile | Nao previsto. Mesmo otimizando OBAT 10x, HCC vira gargalo se nao for tratado. |
| H-PERF-02 | Hash de prefixos/sufixos por bigramas reduz OBAT a O(N) amortizado | **CONFIRMADA + WELDED** (v3, alpha 1.75→1.42, 2.70x em 20k) | `2026-05-19-obat-perf-optimization/` + ADR-0009 | Trigrama (k=3). RT 33/33 OK em D1-D9 + lineitem 1k+5k. Re-val multi-camada zero regressao. Lineitem full 60175 71→18.5min. |
| H-PERF-03 | Eliminar `len()` redundantes via passagem de `len_a`/`len_b` cortar 10-20% | **CONFIRMADA empirica parcial** (v1 = 1.3x) | mesmo sub-exp | Sem hash, ganho modesto. Absorvida em H-PERF-02 welded (idiom embutido). |
| H-PERF-04 | Trigrama de meio dispersa buckets em colunas datetime | **ADIADA (refutada-parcial conceitual)** | `2026-05-20-obat-perf-phase2-trigram-middle/01-profile/` | Profile confirmou max bucket 240x menor com combined_full, MAS hash tradicional nao preserva byte-canonical em datas com prefix popular. Solucao precisaria Patricia trie (out of scope agora). Decisao opcao A: focar H-PERF-05. |
| H-PERF-05 | Otimizar HCC `_detect_compositions` (24% tempo restante) | **investigada-parcial (zero-risk insuficiente)** | `2026-05-20-hcc-perf-optimization/` | Profile confirmou 75% encode. 6 sub-variantes testadas: zero-risk (counting direto, skip trace) so' 1.04x; caps trazem byte loss (3-6%). Counter incremental nao testado (complexo). Decisao: adiar; OBAT (ADR-0009) ja' destrava Pacote 4. |
| H-PERF-05a | Cache `_estimate_baseline_chars` (sub, comp_acc_k) | **adiada** | analise teorica sub-exp 01 | Cache hit baixo (comp_acc_k muda cada iter). Pouco promissor. |
| H-PERF-05b | `_estimate_baseline_chars` counting direto (sem list+join+len) | **CONFIRMADA empirica MARGINAL** (1.03x, bytes IDENTICOS) | `2026-05-20-hcc-perf-optimization/02-prototipos-zero-risk/` | Zero-risk mas ganho minimo (Python ja' otimiza bem list+join). Nao vale welding. |
| H-PERF-05c | Skip `_build_trace`/`_build_rede` (dead code em pipeline) | **CONFIRMADA empirica MARGINAL** (1.04x cumulativo com 05b) | mesmo sub-exp | Zero-risk. Ganho ~0.4s em lineitem 5k. Nao vale welding. |
| H-PERF-05d | Counter incremental (re-conta so' partes afetadas) | **MEDIDO e FECHADO (measured-not-worth-weld)** 2026-06-24: incremental real ~1,2-1,7x pure-Python (NAO 4-5x, rebuild e' ~46% do encode, nao 92%), div +0,03-0,05% so' datetime, RT 100%. A "outra metade" (loop de candidatos) e' ~99% cheap-skip, cortavel so' com reescrita incremental substancial; ganho so' pure-Python (Cython ja' cobre ~2,67x). | `2026-06-24-h-perf-05d-recaracterizacao/` (re-carac) + `2026-05-22-...` (original) | Owner: retornos decrescentes -> nao vale tocar o core. Frente certa = port Cython, nao reescrita do algoritmo. |
| H-PERF-05e | Cap K maximo de sub-tupla (K=4/6/8) | **refutada-parcial** | `2026-05-20-hcc-perf-optimization/03-prototipos-cap-K-iter/` | K=8/6 PIOREARAM tempo (overhead check). K=4 deu 1.11x com +0.05% loss. Marginal. |
| H-PERF-05f | Cap iter_traces (50/30 vs 99) | **refutada (trade-off ruim)** | mesmo sub-exp | i=50: 1.37x/+3.44% bytes; i=30: 1.71x/+5.58% bytes. Viola regra invariante M9 ("zero loss"). **2026-08-13** (commit `ecec44f6`, registrado como `T-BUDGET-DE-BUSCA` numa tabela da STATUS, nunca virou arquivo): o 99 e' o unico teto da busca (`composicional/syntax.py:524`, espelho em `_core/detect.pyx:151`). A auditoria daquele dia (nota local `notas/2026-08/2026-08-13-1900-auditoria-streaming-do-nucleo.md`) mediu o teto nos dois sentidos; os numeros nao tem lab versionado e ficam la'. Uso: parametro natural do modo rapido (`T-PERF-BORDAS-E-MODOS-09` §1). |
| H-PERF-06 | Cython/Rust port de `lcp_len`/`lcs_len` corta Python overhead | **REFRAMED → WELDED** (2026-07-01, DB-7): lcp/lcs descartado; o alvo virou o HCC `_detect_compositions` → **prune welded ADR-0019** + **Cython welded ADR-0020** (~2.67x). Gate compilado = T-CI-3. | ADR-0019/0020 + `src/tcf/_core/detect.pyx` | (era "aberta/lcp-lcs"; ver linha "H-PERF-06 REFRAMED" no fim) |
| H-DA-09d | Heuristica multivariada (lengths + LCP+LCS + variance) | **adiada** 2026-05-23 (H-DA-09c refutada; heuristica atual bem calibrada) | nao testada | T-EXP-H-DA-09c-d-e adiou 09d/e |
| H-DA-09e | Re-avaliar heuristica a cada N strings (adaptativo) | **adiada** 2026-05-23 (idem H-DA-09d) | nao testada | idem |
| H-DA-11 | Auto-detect de min_len otimo por coluna pode capturar ~10% ganho weighted real-world | **WELDED canonical src/tcf** (ADR-0010, **9.87% real-world weighted** em Adult+TPC-H 57 cols) | `2026-05-21-h-da-11-auto-min-len/` (sub-exps 01-05) + ADR-0010 + `../src/tcf/auto_min_len.py` | Confianca: **Alta**. **M9 baseline 1615B EXATO preservado**, RT 100% (D1-D9 9/9 + real-world 57/57). Heur v3 com gating n>=100. Top wins: l_comment -29kB, fnlwgt -22kB, l_extendedprice -20kB |
| H-DA-10 | min_len trade-off existe e pode ser ajustado por dataset | **CONFIRMADA real-world** (9.92% weighted gain em 14 colunas reais Adult+TPC-H; ate -36.78% em fnlwgt; -28% em l_extendedprice) | `08-min-len-trade-off/result.md` + `2026-05-21-revalidacao-categoria-B/03-h-da-10-min-len-realworld/result.md` | Confianca: **Alta** (real-world testado). Generalizou MELHOR que sintetico. Default min_len=3 nao otimo. Hipotese decorrente: H-DA-11 (auto-detect min_len por coluna) |

## Observacoes empiricas (NAO hipoteses: pendentes de teste conceitual)

Achados que pareceram interessantes durante experimentos mas que
podem ser **artefatos do teste**, nao fenomenos reais. Antes de
virar hipoteses, precisam de teste conceitual: replicar em
dataset independente, verificar mecanismo de causalidade.

| ID-obs | Observacao | Origem | Necessario pra promover |
|---|---|---|---|
| O-01 | H-DA-07 deu -58% em D9 wrapper pattern | sub-exp 06 | Testar em outros datasets wrapper-like; N=1 atual |
| O-02 | H-DA-07 deu +72% em D5 mixed patterns | sub-exp 06 | Testar em outros datasets mistos; verificar se sempre piora |
| O-03 | min_len > 3 ajuda em D9 (-33B com min_len=5) | sub-exp 08 | Testar em outros wrapper datasets; verificar correlacao com tamanho de string |
| O-04 | D16a com seq-RLE puro deu -83% sem precisar OBAT cooperar | sub-exp 05 | Testar em outros datasets onde OBAT nao cria refs |

## Pacote 3: Robustez do parser HCC canonical

**Status do pacote**: planejado (aguardando aprovacao do plano).
Origem: EXP-013 TPC-H revelou bug `,` em literais; ADR-0006 fixou
2 bugs (empty-string + whitespace); bug 3 (`,`) requer analise.

| ID | Hipotese | Status | Onde |
|---|---|---|---|
| H-FIX-01 | Escape de `,` em `_escape_lit` resolve bug e preserva M9 | **refutada (Opcao A perde pra Opcao B)**: sub-exp 04: +116B em c_comment vs +7B Op B | `2026-05-18-canonical-parser-robustness/02-opcao-A-escape-virgula/` | Funcional mas overhead maior; Op B preferida |
| H-FIX-02 | Mesma opcao mas re-baseline M9 necessario (D1-D9 tem `,`) | **N/A** (Op A nao escolhida) | n/a | n/a |
| H-FIX-03 | Separator heuristico `*` antes de literal ambiguo (encoder-only) | **WELDED canonical** (ADR-0007 accepted), 10/10 casos minimos OK (era 7/10), M10 1523B preservado, RT 100% real-world | `src/tcf/composicional/syntax.py:435-442` + `2026-05-18-canonical-parser-robustness/05-validar-welding-canonical/` | Confianca: **Alta**. Welded 2026-05-19 (sem doc na epoca); validado + ADR-0007 finalizado 2026-05-23 |

Plano completo: [ADR-0007](../../../../docs/adr/0007-comma-in-literals-bug.md)
+ lab dirty `2026-05-18-canonical-parser-robustness/`.

## Pacote 2: Escape / supressao implicita (ortogonal)

Foco: reduzir overhead de marcadores de escape (`\digits`, `\*`,
`\\`, `\~`) quando contexto permite deducao.

**Origem**: identificada em 2026-05-17 ao revisar body fork da
tentativa 02 (linhas 1 dos D11a-h tem 7-10 backslashes cada). Nao
e' especifico a delta, afeta qualquer body. Antecedente: ticket
`../docs/workbench/_archive/tickets/open/S-supressao-implicita-marcadores.md`
(2026-05-10, v0.5 era).

| ID | Hipotese | Status | Onde |
|---|---|---|---|
| H-ED-01 | Linha 1 do body nunca tem refs → digits sao sempre literais → escape `\` redundante | **refutada-real-world** (0.01% ganho weighted) | `2026-05-21-escape-deduction/01-caracterizacao-escapes/` |
| H-ED-02 | Apos `*` separador, proximo nao-digito-de-ref tem contexto deduzivel | **refutada-real-world** (0.12% ganho weighted) | mesmo sub-exp |
| H-ED-03 | Escape de `*`, `\`, `~` pode ser inferido por posicao em alguns casos | **refutada-real-world** (zero ops escapes em real-world testado) | mesmo sub-exp |
| H-ED-04 | Header da coluna (ex: "tipo=numerico") permite supressao adicional | **adiada** (nao testada, dependeria de H-ED-01..03 funcionar) | n/a |
| H-ED-original | Digit-run valor > current count → literal deduzivel | **refutada-real-world (lower bound)** (1.13% ganho weighted vs criterio 5%) | mesmo sub-exp |

**Quantificacao rapida (sem mexer)**: ~50-60 backslashes na linha 1
dos 8 datasets D11a-h. Se ~50% deduzivel → ~25-30 bytes potenciais.
Cumulativo (nao ortogonal medivel diretamente) com H-DA-01.

## Pacote 3: Outras hipoteses identificadas (registradas em outros docs)

Estas ja' existem em outros docs; replicadas aqui pra centralizar.

### Pre-tx por natureza (lab `2026-05-15-naturezas-e-camada`)

| ID | Hipotese | Status |
|---|---|---|
| H-PT-01 | Pre-tx incremental/delta antes do OBAT | refutada parcial (multi-pass viola vertice triplice); ver `T01-v2-critica-e-direcao.md` |
| H-PT-02 | Pre-tx tz-aware (separar timezone do timestamp) | confirmada, sub-exp 13 do T01 |
| H-PT-03 | Pre-tx unit normalization (ms/us/ns → unit + count) | confirmada, sub-exp 09 do T01 |

### Teoria (memoria do user, sem labs ativos)

| ID | Hipotese | Status |
|---|---|---|
| H-TH-01 | Quebra de linha como marcador (nao estrutura inviolavel) | adiada |
| H-TH-02 | Indice incremental de padroes (Patricia generalizada) | adiada |
| H-TH-03 | Comparacao modular em camadas (pre-tx delta / estrutural / aproximado ortogonais) | adiada |

## Pacote 7: Templated / Checksummed / Lossy (registrado 2026-05-24)

**Origem**: brainstorm 2026-05-24 do owner, catalogado em
[`naturezas-templated-2026-05-24.md`](naturezas-templated-2026-05-24.md).
Estende T02 (Templated) e T04 (Checked) do META-TYPE-ENCODERS.

**Status do pacote**: registrado, **lab nao iniciado**. Reabertura
condicionada a download de datasets dedicados (T-DATA-1) + caracterizacao
real-world (mesmo padrao Pacote 5 enumerated: testar antes de welder).

### Templated puro

| ID | Hipotese | Datasets alvo | Ganho estimado |
|---|---|---|---|
| H-TM-IP4 | IPv4 pre-tx (omit `.` + slots numericos 0-255) | logs com IP (futuro) | -50 a -70% |
| H-TM-IP6 | IPv6 pre-tx (omit `:` + expandir `::`) | logs com IP6 (futuro) | -40 a -60% |
| H-TM-MAC | MAC pre-tx (omit `:` + 6 bytes hex) | logs de rede, IoT (futuro) | -60 a -70% |
| H-TM-CEP | CEP BR pre-tx (omit `-` + 8 digitos) | datasets BR (futuro) | -10 a -15% |
| H-TM-EAN | EAN/UPC pre-tx (delta-aware numerico) | Online Retail StockCode (T-DATA-1) | depende cadencia |

### Templated com pontuacao opcional

| ID | Hipotese | Datasets alvo | Ganho estimado |
|---|---|---|---|
| H-TM-FONE-BR | Telefone BR (detect mascara + extract digits) | CRMs (futuro) | -20 a -30% |
| H-TM-FONE-INTL | Telefone E.164 (composite CC + local) | datasets globais (futuro) | -15 a -25% |
| H-TM-DATA-BR | Data BR (dd/mm/yyyy normalize ISO) | datasets BR (futuro) | -15 a -20% |

### Templated + Checksummed (dual nature)

| ID | Hipotese | Datasets alvo | Ganho estimado |
|---|---|---|---|
| H-TM-CPF | CPF pre-tx (omit `.`/`-` + 2 digits check regen) | D13 CPF, datasets fiscais BR (futuro) | -25 a -30% |
| H-TM-CNPJ | CNPJ pre-tx similar a CPF | datasets fiscais BR (futuro) | -25 a -30% |
| H-TM-TITULO | Titulo eleitor BR (check digits regen) | datasets eleitorais (futuro) | -15 a -20% |
| H-TM-IBAN | IBAN pre-tx (omit espacos + check mod-97) | bancarios EU (futuro) | -10 a -20% |
| H-TM-LUHN | Cartao credito / IMEI (omit espacos + Luhn check) | financeiros (futuro) | -10 a -15% |

### Lossy-recoverable (erro controlado)

Estende #10 de [naturezas-numericas-2026-05-23.md](naturezas-numericas-2026-05-23.md).

| ID | Hipotese | Datasets alvo | Ganho estimado |
|---|---|---|---|
| H-LR-FLOAT-PREC | Float com precisao fixa (round + N casas) | Wine Quality, Beijing PM2.5 (T-DATA-1) | -20 a -40% |
| H-LR-GEO | Coordenadas geo (truncar lat/long pra N casas) | datasets geo (futuro) | -30 a -50% |
| H-LR-MONETARY | Monetario com round automatico (R$ pra 2 casas) | Online Retail UnitPrice (T-DATA-1) | -10 a -25% |
| H-LR-DIST | Erro distribuido (quantize + delta) | sensor data (futuro) | depende noise |
| H-LR-PERC | Percentual aproximado (round) | reports analiticos (futuro) | -10 a -20% |

### Composite (multi-nature por valor)

| ID | Hipotese | Datasets alvo | Ganho estimado |
|---|---|---|---|
| H-CP-DATETIME | datetime ISO decompor em date+time+tz (cada qual sua nature) | D11, TPC-H date cols, logs (futuro) | -30 a -60% |
| H-CP-ENDERECO | Endereco BR (rua+numero+bairro+cidade+UF+CEP) | datasets BR (futuro) | -20 a -40% |
| H-CP-MONEY | Monetario com moeda (currency enum + amount num) | financeiros (futuro) | -10 a -15% |
| H-CP-VERSION | Semver (major.minor.patch + pre + build) | repositorios de pkg (futuro) | -10 a -20% |

### Criterio de reabertura

Pacote 7 abre quando:
1. Owner roda T-DATA-1 scripts -> dados disponiveis em Z:/tcf-data/
2. Sub-exp tipo `01-caracterizacao` mede baseline M10 em datasets-alvo
3. Se ganho potencial >= 15% em 2+ datasets -> abrir sub-pacote (e.g.,
   `2026-MM-DD-pacote7-templated-cpf/`)

Antes disso, **registrado mas adiado**.

---

## Pacote 8: Deteccao de composicao HCC (registrado 2026-06-14)

**Origem**: owner inspecionou a saida 0.7 do README (coluna de e-mails) e achou
uma composicao perdida. Diagnostico confirmado por trace (SideOutputs) + leitura
de `_detect_compositions`. Exemplo: `diego` = `dieg5,3` (`o` + `@acme.com.br`),
onde `o@acme.com.br` tambem e' o sufixo de `bruno`, logo deveria virar UM
fragmento composto e `diego` ser `dieg5` (ref unica).

| ID | Hipotese | Status | Diagnostico / ref |
|---|---|---|---|
| H-HCC-01 | Detector SUBCONTA recorrencias: conta sub-tuplas so' dentro de pecas `'refs'` (`syntax.py:246-255`), ignorando a ocorrencia de DEFINICAO (onde o atom e' literal). Unidades recorrentes como `o@acme.com.br` (define em `bruno` = lit`o`+ref3; usa em `diego` = ref5+ref3) contam R=1 em vez de R=2 e nao sao compostas. Contar adjacencias de ATOMS (incl. a def-as-lit) pegaria a composicao. | **closed-insufficient-gain (adiado)** 2026-06-14: composicoes perdidas CONFIRMADAS + simuladas com custo dinamico (Re-Pair). Ganho realista **1.30% weighted** (teto), free-text only, **cauda longa** (centenas-milhares de regras, net/rule 0.34-2.10). Risco alto (detector core + gate) p/ ROI baixo -> adiar. | `2026-06-14-hcc-composicao-perdida/dynamic_sim_result.md` |
| H-HCC-02 | **Custo de referencia e' DINAMICO/relativo, nao estatico** (meta-hipotese do owner): conforme composicoes sao montadas, a largura dos ids de ref (`n_tam`) muda e altera o custo das refs SEGUINTES. O modelo atual (`net=(R-1)*(baseline-n_tam)`) avalia cada candidato quase-independente. | **confirmada-conceitual (adiado junto c/ H-HCC-01)** 2026-06-14: a estrutura abstrata E' grammar compression (Re-Pair sobre a sequencia completa de atoms), net em bytes, recontado a cada pick. Simulada (`dynamic_sim.py`, RT OK): modela overlap+width. Resultado abaixo justifica adiar. | `2026-06-14-hcc-composicao-perdida/dynamic_sim_result.md` |

**Sintoma menor (nao a causa)**: referenciar um fragmento de 1 char (`5`=`o`) e'
byte-neutro (1 char ref vs 1 char literal); nao e' dano, e' sintoma da unidade
decomposta em vez de composta.

**Implicacoes de um fix (H-HCC-01)**:
- Muda `_detect_compositions` -> muda body -> **re-pina D1-D9/D17a** (intencional, ADR-0024).
- **GATE obrigatorio**: `../tests/test_real_world_snapshots.py` (CLAUDE.md: qualquer
  mudanca no detector). Foi esse gate que pegou prunes que regrediam.
- Respeitar **body-order** dos refs compostos (check `alias_first_line < sub_first_line` ja' existe).
- **Trade-off**: hoje `@acme.com.br` e' compartilhado flat (ref 3x). Compor
  `a@acme`/`o@acme` pode ENFRAQUECER esse sharing. Ganho NAO garantido, medir.

**Caracterizacao** (sub-exp `2026-06-14-hcc-composicao-perdida/`): upper-bound
~1.21% weighted, concentrado em free-text (l_comment 4.5%, ibge municipio 3.8%,
retail Description 2.6%); shareRisk alto nos hotspots -> realizado < upper-bound.

### Decisao final (2026-06-14): ADIAR o weld

H-HCC-01+02 atacadas juntas (como o owner pediu) via `dynamic_sim.py`: Re-Pair
sobre a sequencia completa de atoms, custo dinamico (overlap recontado + width de
id crescente), RT limpo. **Ganho realista 1.30% weighted (teto)**, free-text only,
em **cauda longa** (r@80% = centenas de regras; net/rule 0.34-2.10 chars). Nao ha'
subconjunto barato. Welder no detector core (sob o GATE, com emit de body-order
pra milhares de aliases) por isso = ROI baixo / risco alto -> **closed-insufficient
-gain por ora**. Reavaliar se surgir emit de composicao barato OU caso de uso
free-text dominante. Detalhe: `2026-06-14-hcc-composicao-perdida/dynamic_sim_result.md`.

#### Contexto original do owner (preservado)

**PRATELEIRA: atacar H-HCC-01 JUNTO com H-HCC-02** (nao em duas passadas). Razao:
o estimador de net precisa ser sequencial/dinamico desde o desenho, fazer a
contagem estendida com o modelo de peso estatico atual seria refazer depois.

**Prioridade do owner (afeta criterio do gate)**: ganho em **payload pequeno** da'
vantagem pra certas categorias de transmissao. No pior caso (pessimista), se o
detector dinamico **inflar dados grandes**, o owner **privilegia os pequenos**:
aceita alguma perda em massa pra ganhar no pequeno. Implicacao: o GATE real-world
hoje proibe regressao em colunas grandes (l_comment etc.); essa prioridade pode
**relaxar** isso (minimizar perda grande, priorizar ganho pequeno), mas SO' como
fallback. **Alvo real**: um detector dinamico INTELIGENTE que ganha no pequeno
**sem** inflar o grande (a "matemagica" abaixo). Nao relaxar o gate por padrao;
so' se o trade-off for inevitavel e medido.

**Abordagem pra H-HCC-02 (dynamic detector)**: capturar a **estrutura abstrata**
do problema (refs/composicoes como grafo + custo de id dependente do estado) e
ver se da' pra modelar o custo de forma que a decisao greedy/otima leve em conta
o tamanho RELATIVO da referencia vs da otimizacao, recalculado conforme as
composicoes sao montadas. Owner: "se ficar isso vai otimizar muito".

---

## Pacote 9: datetime-nature (registrado 2026-06-14)

**Origem**: caracterizacao do V2-D (strip de afixo, `2026-06-14-v2d-strip-afixo-
caracterizacao/`). V2-D foi refutado (subsumido pelo OBAT, 0.11% weighted), MAS
os unicos ganhos relevantes foram colunas DATETIME: InvoiceDate 15%, data_cadastro
3.5%. O afixo longo de timestamp (`2010-12...:00`) escapa parcialmente do OBAT.

| ID | Hipotese | Status | ref |
|---|---|---|---|
| H-DT-01 | Timestamps merecem encoder proprio. **GENERALIZADO -> H-STRUCT-01.** | subsumida por H-STRUCT-01 | n/a |
| H-STRUCT-01 | **Split estrutural + V2-B**: tokenizar valores em runs digito/separador; se template uniforme, os grupos de digito viram colunas-campo (template 1x) -> cada campo low-card e' esmagado pelo V2-B. Generaliza decimais, datas, datetimes, CPF/CNPJ. | **WELDED 2026-06-14 (ADR-0026)**: 4o candidato do fallback `min(tcf, raw, dict, split)`, marcador `%`. 19.39% weighted (8 datasets reais). Gate 100% uniforme, sem mecanismo de excecao (refinamento: 1 near-miss em 80 cols). Complementa natures (min). 398 passed, GATE verde. | `2026-06-14-datetime-nature-caracterizacao/` (result + refine_result) |
| H-IMPLICIT-SINGLECOL-01 | **Coluna unica TIPADA sem maquinaria hierarquica** (owner 2026-07-23): numa lista de escalares, `list`-ness/`count`/estrutura sao DEDUTIVEIS (linhas=elementos) -> implicitos; so' o TIPO e' irredutivel. Hoje `[1,2,3]`->`.8H` (envelope `#V`+`\z`+`#count`+`[]`) so' pra preservar tipo. Alvo: single-col tipado = body do orfao + marcador minimo (`#TCF.8:n`, desvio opt-in ADR-0030). String ja' e' 0-overhead (default implicito). | **baseline MEDIDA 2026-07-23**: overhead FIXO ~19-28 B no `.8H` (domina coluna pequena: 46-74%; some na grande). Equivalencia JSON 14/14. Refina o Passo 2. Sem codigo de core ainda. | nota [`2026-07-23-0259`](../2026-07/2026-07-23-0259-implicitude-singlecol-logica.md) + lab `2026-07-23-0300-implicitude-singlecol-massa/` |
| H-DENSE-MODE-01 | **Modo denso c/ marcador de binarizacao** (owner 2026-07-23): 2a camada ORTOGONAL a implicitude do tipo. Um marcador lider declara O QUE/COMO foi binarizado (tipo, bit-width, alfabeto) -> mesmo mecanismo serve bool (1 bit), low-card (bN), e campo binario arbitrario. Forma default = **base64** (textual/editor-safe + ganha pos-gzip); cru so' side-channel; hex fallback. Candidato de `min()` por-coluna (nunca-pior), NAO default incondicional. | **escada MEDIDA 2026-07-23**: base64 = +33% vs cru (84 vs 63 B) mas TEXTUAL; pos-gzip empata (37=37). Ganho so' na ALTA entropia (rand-50 1533->97); baixa entropia o `.8H` atual ja' vence (all-true 36<97). RT+equiv-JSON 35/35. ESTUDO ABERTO, sem weld. | nota [`2026-07-23-0345`](../2026-07/2026-07-23-0345-modo-denso-marcador-binarizacao.md) + lab `2026-07-23-0336-implicitude-bool-escada-base64/` |
| H-ORDER-FREE-01 | **Liberdade de ordem declarada pelo dev** (owner 2026-07-23, ADIADO `.9`): duas coisas distintas, (1) ordenar POR uma coluna reordena todas as linhas juntas, mas achar a melhor chave exige re-encodar muitas vezes = custo combinatorio proibitivo (precisa heuristica/preditor, nao forca bruta); (2) declaracao `order_free` do dev = barato (so' obedece permissao). Liberdade de ordem e' propriedade do SIGNIFICADO, nao do TIPO -> nao inferivel, tem que ser declarada. Default: preservar ordem. | **prêmio MEDIDO 2026-07-23** (lab 1832): ordenar leva education 6668->102 B (**65×**), occupation ->97, workclass ->50, maior alavanca achada (vs 1.86x do bN). ADIADO: faltam custo CPU/memoria do sort, o problema "premonitorio" (saber se vale ANTES de olhar o dado) e o contrato de RT (multiconjunto, permutacao canonica). | nota [`2026-07-23-2324`](../2026-07/2026-07-23-2324-order-free-e-ordenacao-adiado-09.md) + lab `2026-07-23-1832` |
| H-DENSE-MODE-02 | **Segmentacao por regime decidida por telemetria** (owner 2026-07-23): a decisao RLE-vs-denso por segmento e' determinstica (tamanho por formula) e de passe unico; a composicao vencedora e' ADAPTATIVA (fronteira na virada de regime, do run-list), NAO lote de S fixo. Reusa o modelo `savings` do `hcc_seqrle`; compete no FLOOR (nunca-pior). | **MEDIDO + VERIFICADO 2026-07-23** (wf_876541f7 pegou artefato de alinhamento na v1): batch de S fixo e' fragil (perde ate +72 no desalinhado); adaptativo ganha -22..-49 indep. de alinhamento, +6 (~neutro) no homogeneo -> nunca-pior sob FLOOR. Custo honesto: so' o run-list e' de-qualquer-forma; base64+segmentacao sao passo NOVO; `.8H` single-col nao tem ponto de selecao. Bool w=1 so'. | labs [`1533`](../2026-07/2026-07-23/2026-07-23-1533-decisao-rle-vs-denso-passe-unico/) + [`1548`](../2026-07/2026-07-23/2026-07-23-1548-telemetria-decide-lote-rle-vs-b64/) |
| H-DA-12 | **Delta-of-delta (2a diferenca) para date**: `[1o ordinal, 1o delta, dd1, dd2, ...]`. E' o candidato classico de serie temporal (a ideia do Gorilla sobre timestamps) e era **o unico que o projeto NUNCA tinha medido**: o registry cobria delta de coluna (lab `0042`) e delta ciclico (ADR-0040), nunca a 2a diferenca. | **MEDIDA 2026-08-15** (lab `2026-08-15-0400-date-processo-de-compressao`, 6 transformacoes x 14 regimes, formato FIXO, **0 falhas**, cada uma validada pela propria inversa): **TEM NICHO PROPRIO**. Em `esparsa-ordenada` (saltos de 1..40 dias, crescente): nucleo 6637, ordinal 3854, delta 772, **delta2 605 B**, vence os tres, e e' **84,3% abaixo do ordinal welded**. Mecanismo: com saltos irregulares MAS crescentes, a 1a diferenca continua irregular (1..40) enquanto a **2a oscila em torno de ZERO**, alfabeto pequeno perto de zero e' o que o nucleo come bem. E' exatamente o caso que o `T-DATA-ALVO-DELTA` registrava como sobra (*"sobram pro delta-coluna: espalhado-ordenado (644)"*), **o delta2 faz 605**. Fora desse regime ele perde (diaria 25 vs 22 do ordinal; uteis 336 vs 30), entao e' candidato de `min()`, nunca default. | aberta (medida, nicho identificado) | lab `experiments/lab/dirty/2026-08/2026-08-15/2026-08-15-0400-date-processo-de-compressao` |
| H-DENSE-MODE-03 | **Largura do ESPACO DO TIPO em vez da cardinalidade do dominio**: o dominio NAO viaja (owner 2026-08-14, sobre a hora: *"talvez se ele tiver uma forma binarizada propria para o espaco de numeros dele, ja' que vai de 0-24 e 0-60"*). E' a **inversao consciente do ADR-0036** (*"densidade por CARDINALIDADE, nao por tipo declarado"*). **PRIOR ART**: o PRINCIPIO existe e esta' soldado, **ADR-0037** se chama literalmente *dominio IMPLICITO* (*"a pergunta nao e' como declarar o dominio, e' QUANDO ele pode NAO viajar: quando e' fixo por tipo"*), medido la': os **15 B** entre `b2` (79) e o bN tipado (94) *sao exatamente o dominio que deixou de viajar*. Mas so' p/ dominio FECHADO de 2-3 valores. **Derivar `w` de uma FAIXA (`0..23`->5 bits, `0..86399`->17): NAO EXISTE**, as 9 ocorrencias de `log2` no repo sao todas `ceil(log2 k)` sobre distintos observados. A H-DENSE-MODE-01 fala em bit-width e *campo binario arbitrario*, mas ali isso e' **blob de bytes**. E a HORA e' **o exemplo canonico do ponto cego**, registrado em **ADR-0018 desde 2026-05-27**: *"beijing `hour`, 24 unicos -> 228,8% de inflacao… entropia ~5 bits/linha, poderia ir pra <15%"*, nunca perseguido por esta via. | **MEDIDA 2026-08-14** (lab `2026-08-14-2320-hora-binarizada-pelo-tipo`, 6 casos x 5 formas + virada em 11 cardinalidades, **0 falhas**). **(1) POR CAMPO E POR ORDINAL CUSTAM O MESMO**: `5+6+6 = 17` bits e `ceil(log2 86400) = 17`, porque `2^5·2^6·2^6 = 131072 = 2^17`; medido **5682 vs 5683 B**. A escolha entre elas nao e' de tamanho. **(2) BINARIZAR DESTROI A ESTRUTURA**: nos regimes regulares o **ordinal DECIMAL vence por ordens de grandeza** (cada-minuto **53 B** vs 4095 do bit-packed = **77x**; cada-segundo **50 B** vs 5683 = **114x**), porque o decimal e' progressao aritmetica e o seq-RLE a esmaga *independente de n*, enquanto o bit-pack tem piso `n x 2,83 B` que **nada faz descer**. E' a mesma razao por que o `data-iso` escolheu decimal: *deixar a aritmetica visivel*. **(3) O NICHO E' PRECISO, e e' um limite de NAMESPACE**: a virada (com `k` isolado da regularidade por LCG) cai **exatamente onde o nucleo para de usar o bN**, header vai de `B87d0` (k=144, 3921 B) para `#TCF.8` literal (k=288, 9838 B contra **5683** do tipo). Motivo no codigo: `dominio_bn.py:70` **`MAX_W = 8`**, *teto do NAMESPACE: `w` de 1 a 8*, porque a largura ocupa **um digito so'** no header. **Acima de 256 distintos nao ha' candidato denso nenhum**, e' o buraco onde esta hipotese existiria. Algebra confere: denso vence enquanto `n < 6[k(L+1)+2]/(17-w)`, com `L=11` (grafia ESCAPADA `\08:\30:\00`); p/ `k=256,w=8` da' `n<2049`, e a medicao a n=2000 bate. **(4) NA COLUNA REAL** (`retail`, k=564, n=2000): texto 10619, ordinal-decimal 10120, **tipo-5+6+6 = 5682 (-46,5%)**. **3 ACHADOS DA ALGEBRA**: `w` e' **escolha de RESOLUCAO** (`HH:MM`->11 bits, `HH:MM:SS`->17, com ms->27; cada bit custa `n/6` B); **o null sai de GRACA** (`2^17=131072 > 86400` deixa **44.672 codigos livres**, como o slot 3 do `b2`; no bN o null pode empurrar `w`); e **o denso nao tem o teto de 256**. **BLOQUEIOS**: (a) **`w=17` nao cabe na gramatica**, o `<modo>` do indice 7 e' MONO-CHAR (`decoder.py:429`, `resto[:1]`), e essa e' a UNICA mudanca de wire exigida (o namespace de modo ja' reserva letras p/ *subtipos mapeados*, estado *PREPARADO, nao construido*); (b) **`pack_w` NAO valida faixa**, `format(3,'01b')` da' `'11'` sem truncar, entao `pack_w([3,0],1)` corrompe calado; hoje inalcancavel, mas um modo por espaco do tipo poe a checagem `0 <= v < 86400` na conta do chamador; (c) **`24:00:00` fica FORA de `0..86399`**, e' a peculiaridade (4) do fechamento da hora cobrando; (d) o ganho e' **TERMINAL** (base64 e cru empatam pos-gzip: 37 e 37 B; e o gate do bN deu 8,8% terminal vs **1,7% pos-brotli**). **3 CONDICOES DE APLICABILIDADE, medidas**: k > 256 **E** ordem irregular **E** leitura terminal. A coluna real satisfaz as tres. **LACUNA**: o dataset canonico da hipotese (`beijing-pm25.db`, o das 228,8% do ADR-0018) esta' com **0 bytes**. | lab `experiments/lab/dirty/2026-08/2026-08-14/2026-08-14-2320-hora-binarizada-pelo-tipo` |

| H-FLOAT-GRAFIA-01 | **Grafia fracional p/ dizimas** (owner 2026-08-14): `0.333333333333` -> `1/3…12` (fracao + nº de casas), **LOSSLESS por grafia**, so' muda o corpo, RT byte-a-byte; candidato do `min()` como a escala, SEM gate do Pacote 10. Achavel por fracao continua (`Fraction.limit_denominator`) + verificacao de re-emissao. Dizima genuina nasce de DIVISAO (rateio/parcelamento, o proprio exemplo do owner). Testar JUNTO com escala-com-excecoes (desenho ALP): provavel nicho, a escala deve dominar na frequencia. | **MEDIDA 2026-08-14** (lab `2026-08-14-1745-grafia-fracional-e-escala-com-excecoes`): mecanismo PROVADO (126/126 byte-a-byte; a verificacao por re-emissao AUTO-PROTEGE, recusa `2.718281828`/`0.30000000000000004`/`12.3456789` sozinha), ganho MEDIDO onde ha' dizimas DISTINTAS (`dizima-variada` 160->94 B, **-41%**) e quase nulo onde o RLE ja' resolvia (`dizima-uniforme` -3 B, o par de contra-prova isolou a causa). **MAS o corpus tem n=1**: `wine.alcohol` e' a unica coluna com dizima em 186 colunas / 31 float; 9 conversoes em 2000 la', ZERO nas outras 4 reais. Decidir por ela pede corpus com rateio/divisao (a propria origem que o owner descreveu: parcelamento). **Irma nova: escala-com-excecoes** (desenho ALP), resolve os DOIS modos de falha da escala pura e **reusa o `MARKER_LITERAL='_'` que o core ja' tem soldado**, nao precisa de grafia nova | nota [`2026-08-14-1739`](../2026-08/2026-08-14-1739-loss-e-lossless-alterado-pesquisa.md) + lab `2026-08-14-1745` |

---

## Pacote 10: LOSS (lossy), registrado 2026-06-14

**Origem**: owner ampliou o escopo do V2-C: "loss de dados e amplo e e PRO TCF
FAZER SIM". Revisao exaustiva (workflow 9 vertentes + critico) em
**`loss-taxonomia.md`** (eixo principal = CONTRATO de recuperacao). PoC do
maior-resto valida a ideia-chave (soma exata, loss-no-agregado).
**Refs externas (pesquisa 2026-08-14, nota `2026-08-14-1739`)**: dentro-de-tolerancia
= error-bounded lossy da computacao cientifica (SZ3/ZFP; survey ACM 2025 com 47
compressores); soma-preservada = controlled rounding da estatistica oficial (Sande,
FCSM 2005; maior-resto e' o metodo canonico, confirma o PoC).

**DECISAO DE ESCOPO (owner, 2026-06-15)**: o ciclo **0.7 permanece lossless-puro**.
Lossy NAO entra no 0.7, vira **roadmap v2.0**. V2-C round-puro (nicho ~1.5%, so'
wine) e' fechado como caracterizacao de referencia, NAO welded. Quando o lossy for
perseguido (v2.0), comecar pela vertente **cross-coluna** (H-LOSS-02,
`valor=soma(parcelas)`, maior teto) e nao por round simples, sob GATE real-world
N>=5 e a meta-camada de contrato (H-LOSS-00) como pre-requisito. Nenhuma das
H-LOSS-* abaixo entra em src/tcf sem nova decisao explicita do owner.

| ID | Hipotese | Status | ref |
|---|---|---|---|
| H-LOSS-00 | **Meta-camada de contrato** (ABS/REL/DECIMALS/AGG/DIST) + marcador inspecionavel no header + teste valida-invariante. PRE-REQUISITO de toda perda. **VOCABULARIO DERIVADO 2026-08-14** (direcao do owner: *"orientado a estatistica de perdas e erros… se a perda significa algo como 1% numa soma ou multiplicacao"*), testado por reducao mutua contra 5 areas: **4 eixos irredutiveis + 1 qualificador**. `quantum` (grade absoluta, **estritamente mais forte que `abs`**: a norma monetaria exige o valor EXPRESSAVEL em centavos, nao apenas perto de um); `abs` (compoe sob SOMA); `rel` (compoe sob PRODUTO, GUM Eq.12; as duas operacoes que o owner citou pedem os DOIS eixos); `agg-exact` (restricao de CONJUNTO, nenhuma tolerancia pontual a implica; obriga ALOCACAO, nao arredondamento local); e **`mode`** (half-even/half-up/down/stochastic) como qualificador OBRIGATORIO, porque duas normas com o MESMO quantum divergem no modo e o modo decide o VIES, e' a distincao do HMRC (arredondar p/ baixo e' concedido a invoice traders porque *o erro cancela na contraparte*, e NEGADO a retalhistas porque sem contraparte o vies vira perda de receita). **`significativos` COLAPSA em `rel`** (s sig ~ eps 5e-s). Isto SUBSTITUI o "comecar minimal: DECIMALS + AGG-soma" da taxonomia §4, certo na direcao, curto em 2 eixos. **+2 achados fora dos eixos**: (i) **apresentacao != armazenamento**, HMRC manda calcular a 5-6 casas e apresentar a 2, e a GUM 7.2.6 manda reter guard digits; duas areas chegaram na mesma estrutura de 2 niveis; (ii) **coluna DERIVADA por subtracao nao e' coberta por vocabulario pontual nenhum**, pelo lema de Sterbenz a subtracao e' EXATA e o erro vem todo dos inputs ja' arredondados, com amplificacao |x|/|x-y| ilimitada; logo *gravar a diferenca vs deduzi-la do par* vira CLAUSULA DO CONTRATO DE ERRO, nao questao de bytes (toca materializacao-minimal e o DERIVED-DROP H-LOSS-02). **PROTOTIPADO 2026-08-14** (lab `2026-08-14-2110-parametro-de-tolerancia-float`, 12 pedidos x 3 colunas, **0 falhas**): a forma do parametro esta' DE PE', 4 eixos que compoem por AND + `mode`, tres estagios **derivar -> aplicar -> VERIFICAR**, e fail-loud quando a tolerancia nao e' realizavel. **PRIOR ART ACHADO**: `H-smart-rounding` (`docs/workbench/_archive/tickets/frozen/`, 2026-04-10, status OPEN) ja' propunha `EncodeConfig(max_error_pct=...)` com *"precisao derivada de tolerancia (inovacao)"*, **as 4 tarefas dele seguem DESMARCADAS**; este lab e' o primeiro teste. **ACHADO NOVO**: o `mode` nao e' so' VIES, ele muda a MAGNITUDE do bound e portanto a FORMULA da derivacao (`down` erra 1 passo inteiro, `half-*` erram meio); com a formula de meio passo o `mode=down` prometia 1% e entregava ~1,01% em `wine.density`, e **a verificacao recusou** em vez de entregar dado violando o proprio contrato. **MEDIDO**: `wine.density` com `rel=1%` cai **93,0%** (10137->708 B); `quantum=0,1 + agg=soma` no `retail.UnitPrice` custa **118 B** e derruba o erro da soma de 0,01389% p/ **0,00037%** (37x), o trade explicito que o parametro torna declaravel; `agg` sozinho economiza **0%** (realoca, nao corta, o valor dele e' o CONTRATO); e `rel` e' **inutil em money real** porque a cauda inferior amarra (um item de 0,001 obriga a coluna a 4 casas), o que casa com a norma (ISO 4217 define *minor unit*, nao percentual). **FALTA**: o MARCADOR NO WIRE, hoje o laudo e' objeto Python, e dado ajustado que viaja sem declarar contrato e' indistinguivel de exato. E' a outra metade desta hipotese e pre-requisito de qualquer weld. | aberta (prototipada 2026-08-14; falta o marcador de wire) | taxonomia §4 + nota [`2026-08-14-2010`](../2026-08/2026-08-14-2010-perda-propagacao-de-erro.md) |
| H-LOSS-01 | **Residuo-redistribuido (soma/media/grupo)**: maior-resto/error-diffusion; loss por-linha, soma EXATA. A ideia-chave do owner (parcelamento). **MEDIDO 2026-08-14** (lab `2026-08-14-2145-agg-soma-e-streaming`, 3 formas x 3 casos, 0 falhas), a pedido do owner (*"dependendo da forma que eu peca, tem que ver se ele fica stream compativel"*): sao **TRES implementacoes do MESMO contrato**, e elas diferem exatamente em streaming. **maior-resto** (Hamilton): soma exata, mas **2000 leituras antes de emitir o 1o valor**, prefixo de ENCODER = 100% da fonte, a mesma assinatura algebrica do bN modo `C` e do split embutido, que o repo ja' classificou como *decodavel, nao-emitido-por-default, opt-in*; e e' a linha "buffer > O(1)" que a ADR-0002 refuta mesmo com ganho. **difusao-de-erro** (Floyd-Steinberg 1-D): le 1, emite 1, mantem **1 float** de estado, e a soma sai **exata na escala de d** nos 3 casos, por **+2,0% de bytes** (3028->3090) e **o dobro do erro por linha** (1 passo vs 1/2). **ancora**: a mais barata (**2955 B**) mas e' **OUTRO CONTRATO**, as linhas NAO somam ao total; e a variante trailer, que seria streamavel, ja' esta' REPROVADA (`T-PULSO-SINGLE-COL`). **CORRECAO ao PoC de junho**: registrei que o maior-resto erra 1 passo e o ingenuo 0,5; medido, o maior-resto erra **meio passo** neste dado (ele ordena por residuo e vira quase `half-up`), quem erra 1 passo e' a difusao. **E separa duas nocoes**: o prefixo do DECODER ficou **19 B nas tres formas**, identico, a diferenca e' toda do lado do encoder. Logo `agg` precisa de um SEGUNDO eixo (`agg_forma`), porque "preservar a soma" nao determina o como, e o como decide se cabe num pipe. | aberta (alta); PoC OK; 3 formas medidas 2026-08-14 | taxonomia §1a + poc_soma_preservada.py + lab `2026-08-14-2145-agg-soma-e-streaming` |
| H-LOSS-02 | **Cross-coluna / DERIVED-DROP**: `C=f(A,B)` dropa coluna inteira; lossless se residuo=0, exato-no-agregado se residuo redistribuido. **Mais promissora** (critico). Exige estrutura cross-coluna no formato. | aberta (alta, maior teto) | taxonomia §3 |
| H-LOSS-03 | **Round precisao-fixa** (V2-C): casas/sig-figs. Pedra fundamental do vocabulario lossy; ganho nicho ~1.5%. **RESSALVA 2026-08-14**: o PoC de junho reportou bytes **SEM RT VALIDADO** (importou `decode` e nunca chamou), viola o §RT; e seus numeros SINGLE-COL estao obsoletos em **2,5x-13x** porque a rota single-col melhorou desde entao. Re-medido com a checagem no lab `2026-08-14-1745` (os valores JA' ARREDONDADOS atravessam encode/decode identicos): `wine.density` d=2 **10137->708 B (-93,0%)** com soma exata, `retail.UnitPrice` d=1 -18,7% com soma exata. **PRECO QUE O PoC NAO DECLAROU**: o maior-resto erra ate' **1 passo** por linha, o ingenuo ate' **0,5**, preservar a soma CUSTA erro por-linha. | caracterizada (nicho pequeno); re-medida 2026-08-14 | `2026-06-14-v2c-lossy-round-caracterizacao/` + lab `2026-08-14-1745` |
| H-LOSS-04 | **Quantizacao/binning** (codebook k-means + indices, reusa dict V2-B). Domina round a igual erro em dist. concentradas. | aberta (media) | taxonomia §1b |
| H-LOSS-05 | **Truncamento temporal** (granularidade/snap). Melhor ganho/risco datetime; reusa split+cadence+seq-RLE. | aberta (media) | taxonomia §1b |
| H-LOSS-06 | **Lossy categorico/ID** (merge-OUTRAS, hash, remap-ID). Remap-ID = maior teto em UUID/ID opaco; precisa cross-coluna. | aberta (media) | taxonomia §1c |
| H-LOSS-07 | **Lossy texto** (normalizacao, near-dedup fuzzy, stemming). Alert-only via SideOutputs primeiro. | aberta (media-baixa) | taxonomia §1c |
| H-LOSS-08 | **Transformada/modelo+residuo** (regressao/DCT/wavelet/low-rank) p/ SERIES. Lossy classico; nicho telemetria. | aberta (media) | taxonomia §6 |
| H-LOSS-09 | **Composicao de perdas** (ordem canonica + algebra de erro/ancora). Pre-requisito de seguranca p/ 2+ natures lossy. | aberta (arquitetural) | taxonomia §4 |
| H-LOSS-10 | **Budget / rate-distortion** ("menor arquivo com erro <= E"). Liga com foco byte-level. | aberta (media) | taxonomia §4 |
| H-LOSS-11 | **Tipos esquecidos** (JSON/lista, geo/geohash, bool/enum, unidades) + **inter-linha** (near-dedup de linhas + multiplicidade). | aberta (baixa, sob demanda) | taxonomia §2,§6 |

**Sequenciamento sugerido**: H-LOSS-00 (contrato) -> H-LOSS-02 lossless (cross-coluna
prova-de-conceito) -> H-LOSS-01 (residuo-soma) -> H-LOSS-04/05. Resto sob demanda.

---

## Pacote 11: Tratamento de valores estruturados (CPF e afins) (registrado 2026-06-16, alvo 0.8)

**Origem**: ao caracterizar o CPF no exemplo do README (2026-06-16), o owner separou
DOIS tratamentos **ortogonais** pra valores estruturados digit-heavy (CPF, CNPJ, IP,
telefone, datas, EAN...). Sao caminhos distintos, nao concorrentes:

**(1) Filtro / nature (SEMANTICO, conhece o tipo), JA PLANEJADO/welded.**
SPEC_CPF/CNPJ/IP ([ADR-0015](../../../../../docs/adr/0015-natures-templated-checked-weld.md))
tira a pontuacao, guarda so' os digitos uteis e regenera o digito verificador no decode.
Welded p/ CPF/CNPJ/IP; os demais templated/checksummed estao no **Pacote 7** (H-TM-*,
aguardam T-DATA-1 + caracterizacao). E' opt-in e conhece a estrutura do tipo.

**(2) Repeticao INTRA-LINHA (GENERICO, nao conhece o tipo). NOVO, alvo 0.8.**
Caracterizacao empirica (2026-06-16, `encode` real):
- `111.111.111-11` tem repeticao INTERNA (`111.` x3) que o pipeline atual **NAO fatora**.
- O que existe hoje e' tudo **interlinha**: `*N|` = linha inteira repetida adjacente
  (`*3|\111.\111.\111-\11`); `^N` = valor inteiro repetido em qualquer posicao.
- NAO existe captura de repeticao de substring **dentro de um unico valor** (intra-linha).
- Agravante: digito no corpo escapa (`\`) pra nao virar indice de ref -> valor digit-heavy
  **incha** em modo-TCF (`111.111.111-11` 14 chars -> `\111.\111.\111-\11` 18 chars) ->
  por isso cai no **raw fallback** (`!`) no multi-col.

| ID | Hipotese | Status | ref |
|---|---|---|---|
| H-INTRA-01 | Capturar repeticao de substring **intra-valor** reduz bytes em valores estruturados digit-heavy. Recurso novo, decidir o **engine**: OBAT (tokenizar sub-runs dentro do valor) OU HCC (compor atoms intra-valor). | aberta (alvo 0.8) | caracterizacao 2026-06-16 |
| | **PRIMEIRA MEDICAO 2026-08-14** (o owner reabriu com a grafia `0.3(14x0)4` / linha-fantasma). **O nucleo captura ZERO run intra-valor, e e' estrutural**: o OBAT so' compara EXTREMIDADES (`core/online.py:58-71`, sem offset interno em lugar nenhum) e o miolo vai VERBATIM pro wire (`core/online.py:234-236`); o HCC opera sobre ids de atomo, nao chars. Curva medida com ajuste EXATO: 1 valor `bytes = n+11`, 20 distintos `bytes = 20n+69` -> **1,000 B por char repetido por linha, zero amortizacao** ate' n=128. O OBAT tambem NAO dedupa run infixo entre valores distintos. **TETO no corpus: 0,0031%** (11 de 186 colunas tem run>=6, e elas se partem em 2 familias): padding de ID (`Clerk#000000004`, 99% dos casos) o OBAT+HCC **ja' comem como prefixo compartilhado**; cauda de float (`wine.alcohol`, UNICA instancia) e' onde pagaria: **-1,89% na coluna**. **CONTRA-PROVA (medida no lab, e ela mudou de coluna)**: o `o_clerk` NAO custa (-1,70%); quem custa e' o **`c_name`** (**+6,90%**), porque seus 1500 valores sao uma PROGRESSAO ARITMETICA que o seq-RLE esmaga para **87 B**, e colapsar os runs DESTROI a progressao, o run ali nao e' redundancia sobrando, e' o que SUSTENTA outro mecanismo. Break-even em L~6-7. **BLOQUEIOS DA GRAFIA INLINE**: o `*` ja' e' o separador `lit->lit` (`syntax.py:607-617`, byte-load-bearing), `0.3*14*0*4` colide com o parser; e o contador e' digito, que escapa (e' o proprio H-INTRA-02). Desbloqueio = **H-REF-03** (alfabeto por complemento), nao grafia nova. **E os mesmos 40 valores ja' sao atacados pela H-FLOAT-GRAFIA-01**: sao `n/30`, entao o run e' o SINTOMA e a fracao e' a CAUSA. Continua ADIADO, agora com numero. | aberta (medida, adiada) | nota [`2026-08-14-2010`](../2026-08/2026-08-14-2010-rle-intra-valor.md) + **lab** `2026-08-14-2010-rle-intra-valor-medida` |
| H-INTRA-02 | Interacao com o **escape de digito** (`\`): fatorar a repeticao reduz o numero de `\`? Ou o escape come o ganho? Medir o net real. | aberta | n/a |
| H-INTRA-03 | **Overlap** com nature (1) + split estrutural (ADR-0026): o ganho intra-linha generico e' marginal/redundante onde nature ou split ja' atuam? Medir o INCREMENTO antes de welder (anti-incidente 2026-05-21). **Vide tb V2-RLE-STREAM (Pacote 11-bis)**: o achado de 2026-06-19 mostra que a repeticao capturada depende do LAYOUT (runs longos -> tcf-`*N|`; runs curtos skewed -> dict-stream; intra-valor -> H-INTRA), caracterizar H-INTRA ANTES de reabrir V2-RLE (podem se subsumir). | aberta | [V2-RLE-STREAM](../../old/refuted/2026-06-19-v2rle-stream-caracterizacao/result.md) + [estudo](../2026-06/rle-familia-estudo.md) |
| H-NAT-MARK-01 | **Marcador de nature auto-descritivo** no header (tag `cpf`/`cnpj`/`ip` por coluna) pra o `decode` reconhecer a nature SOZINHO. Hoje as natures sao opt-in **OUT-OF-BAND**: o `.tcf` nao diz "esta coluna e' CPF", entao `decode` precisa receber `nature=` (provado: `decode(blob)` sem nature devolve o base-94 cru). O proprio codigo nota "futuro: header carry spec id". Format change (tag `:` SUFIXO do nome no meta-line, `#TCF.7->#TCF.8`, resolucao CORE-ONLY, id desconhecido->cru+flag) -> 0.8. | **DESIGN FEITO -> PARADO em (A)** (owner 2026-06-17): ADR-0027 `proposed`; nao vale o magic permanente AGORA (gate >=15%/2-reais nao bate; DX ja' tem rota zero-core via registry gadget). Revisitar com 2o nature real. | [ADR-0027](../../../../../docs/adr/0027-nature-mark-header-self-describing.md) + [design](../2026-06/f2-nature-mark-header-design.md) |
| H-NAT-MARK-02 | **Linguagem/registry MODULAR de SPECs em pasta** (plugin, direcao owner 2026-06-16): cada filtro = modulo spec auto-contido (regex + check_fn/transform + spec-id), e um registry descobre os de `natures/` + os de TERCEIROS (drop-in). Permite que outros desenvolvam filtros proprios. **NAO e' versao de formato** (API/registry Python; output base-94/padded identico). **VIRA versao** so' no elo de interop: pra um spec de terceiro ser auto-decodavel sem combinar out-of-band, precisa de **spec-id no header** (= H-NAT-MARK-01, 0.8). Logo: a API/pasta e' pre-1.0 barato; o "spec viaja no header" e' 0.8. | **F1+F1.5 FEITOS** (gadget `scripts/natures_compiler/`: compilador DSL + registry; 14 testes; achado CEP/MAC precisam spec novo) | `scripts/natures_compiler/` + `filtros-dsl-plano.md` |
| H-CONST-01 | **Constantes notorias como slot interno** (pi, e/euler, phi, sqrt(2), tau), pedido do owner 2026-08-14: *"tipos notorios como PI e E, no mesmo esquema de dicionario previamente declarado interno. Mas isso pode esperar, so' lembre pra depois"*. **VARREDURA: NUNCA foi discutido** (41 ADRs, 84 tickets, todas as notas, historico do git, zero). **Mas o ESQUEMA e' do proprio owner e ja' esta' registrado 3x**: H-CODEBOOK-01 tier 3 (*"tipos NOTORIOS... a tabela e' senso comum, nao precisa estar no blob"*, 2026-06-24), H-TYPE-07 dict interno (*"petrificado no formato; ate' a referencia fica interna"*, 2026-07-08), e `T-TIPOS-CONFORTO-MAP` (slots `4..13` livres, `14/15` earmarked pelo owner), **e' o slot literal onde pi cairia**. **PRECEDENTE**: `syntax.py:44-47`, os slots baixos vem do FORMATO e NAO viajam; hoje sao 5 tabelas congeladas. **O PROBLEMA QUE O PRECEDENTE NAO COBRE**: as 5 sao **dominio FECHADO de 2-3 valores, fixo POR TIPO**; uma constante e' um valor de **precisao arbitraria**. E a lei do projeto ja' responde, **canonicidade por re-emissao** (5 aplicacoes soldadas, 4 bugs historicos, norma escrita: *"guard de re-emissao e' lei; todo eixo novo nasce com ele"*). Consequencia: **um slot de constante e' UMA GRAFIA EXATA, nao um conceito**, `3.14159` e `3.141592653589793` sao entradas DISTINTAS, e um mapa que casasse "qualquer prefixo de pi" quebraria o RT byte-a-byte. **EVIDENCIA QUE FECHA**: no lab `2026-08-14-1745` o `2.718281828` (Euler truncado) **foi RECUSADO sozinho** pelo guard de re-emissao, a ideia ja' encontrou a lei do projeto uma vez e perdeu. **BLOQUEIOS FORMAIS**: `T-FLOAT-SLOTS` (a ordem canonica dos slots baixos nao esta' fixada) e a pergunta nao-escrita *"o `repr` de float e' contrato de formato?"*, que e' literalmente "quantos digitos". **GATE DE CORPUS**: zero ocorrencias de constante matematica literal em 186 colunas. | **registrada a pedido ("lembre pra depois"), 2026-08-14** | `docs/theory/float-e-variantes-consolidado.md` §8 |
| H-CODEBOOK-01 | **Outer-dict / codebook compartilhado** (versionado por data): mapear valor -> indice numa tabela-PADRAO EXTERNA que os dois lados ja' tem (estilo shared-dict do brotli/zstd); header carrega `(codebook-id, versao)`. Difere do V2-B (que embute a tabela inline). | aberta (baixa). **Veredito**: no caso TABULAR **subsumido por V2-B+split** (ja' capturam sem dep externa); nicho = payload minusculo indexando tabela grande (IBGE/CNAE/ISO). CEP: nenhuma acao (TCF ja' trata, lossless, zeros preservados). CPF/CNPJ: nao se aplica (IDs unicos). | `cep-outer-dict-codebook-pesquisa.md` |

| H-NAT-BOOLSTR-01 | **Spec de bool-em-string** (owner 2026-07-17): `'true'`/`'false'` (e grafias) numa coluna STRING ganham um spec que os mapeia p/ o tipo bool interno, **como o CPF**: valor que casa comprime, valor fora do padrao cai em literal (bypass). Owner: "o true/false em string tambem poderia sofrer um spec pra facilitar". **CLASSIFICACAO (medida)**: e' **OTIMIZACAO (.9)**, NAO estrutura, o dado ja' faz RT byte-exato como string (string-core preserva a CAIXA de graca: `'true'`/`'True'`/`'TRUE'` distintos, medido); o spec so' economiza BYTES p/ repetidos. A preocupacao "o spec interno tem que lembrar a caixa (True<>true)" e' resolvida pelo MESMO mecanismo do CPF: `by_status` marca `format_mismatch` -> literal; grafia canonica != interno -> gasta marcador no body mostrando como expande, ainda usando o tipo. Distinto do P2 (`.8H` tag `b`, que e' bool JSON TIPADO, nao string). | `aberta` (`.9`, familia META-TYPE-ENCODERS/natures); confianca: Media (mecanismo ja' existe; ganho a medir) | medicao 2026-07-17 (bypass 5000/5000) |

**Notas de decisao (do owner, 2026-06-16)**:
- Os dois caminhos coexistem: (1) e' semantico/opt-in (o usuario diz "isto e' CPF"),
  (2) e' generico/automatico (vale pra qualquer valor com repeticao interna).
- O recurso (2) e' **format change** (novo marcador/gramatica) -> grupo de formato
  **#TCF.8**, ciclo **0.8** (ADR-0024: minor do formato != badge de versao do pacote).
- OBAT vs HCC = **a decidir** (caracterizar antes). GATE real-world obrigatorio (toca core).
- Medir o overlap (H-INTRA-03) ANTES de welder: nature + split + dedup `^N` ja' cobrem
  parte dos casos; o generico so' vale pelo INCREMENTO sobre eles.

### Pacote 11-bis: V2-RLE-STREAM (follow-up V2-B, caracterizado 2026-06-19)

RLE no **stream de indices do V2-B** (`@dict`). Membro da **familia RLE** (ver mapa em
[`rle-familia-estudo.md`](../2026-06/rle-familia-estudo.md)): compete com o RLE de linha `*N|` (tcf, ADR-0016) e
e' tematicamente vizinho do RLE intra-valor (H-INTRA, Pacote 11).

| ID | Hipotese | Status | ref |
|---|---|---|---|
| H-V2RLE-01 | RLE no stream de indices V2-B, uso **GERAL** (tabelas largas / com compressor a jusante). | **CLOSED-INSUFFICIENT-GAIN** (2026-06-19): +1,19% weighted/7 reais, 0/7 >=15%, **-1,39% sob brotli** (some/inverte). | [lab result.md](../../old/refuted/2026-06-19-v2rle-stream-caracterizacao/result.md) |
| H-V2RLE-02 | RLE no stream no **NICHO textual-puro** (payload minusculo, low-card texto **skewed**, ordem natural, sem compressor a jusante). | **ABERTO p/ decisao do owner**: situacao +55%, workclass +22% (2 reais >=15% no nicho); estreito + brotli-fragil. Weld = #TCF.8 + GATE. | [lab forms](../../old/refuted/2026-06-19-v2rle-stream-caracterizacao/result_forms.txt) |

**Achado-chave (overlap)**: clusterizado/`sort_by` **FLIPA** a coluna pro modo `tcf`, o `*N|` do
OBAT/HCC captura os runs longos e **vence o fallback** (o dict nem e' escolhido). H-V2RLE so' sobra em
runs **curtos + skewed** (ordem natural). Ver tb [H-INTRA-01/02/03](#pacote-11) (Pacote 11) e
[ADR-0025 V2-B](../../../../../docs/adr/0025-v2b-dictionary-categorical-weld.md). ROADMAP: linha V2-RLE-STREAM (Tier 1).

### Pacote 11-ter: Dicionario GLOBAL / cross-column no cabecalho (H-GDICT, owner 2026-06-19)

**A ideia que o owner de fato queria** (distinta do V2-RLE-STREAM acima, esse era RLE no stream;
este e' compartilhar o DICT). Insight: o OBAT/HCC ja' cria um **dicionario IMPLICITO** por coluna,
a 1a ocorrencia define o atom, repeticoes viram `^N` (indice do N-esimo distinto; verificado: numa
coluna so', `^1`=ATIVA, `^2`=BAIXADA... = um dict). O V2-B torna isso EXPLICITO por coluna (`@table`
+ stream). **Cada coluna guarda a propria tabela**: redundante quando colunas COMPARTILHAM valores
(verificado: 2 colunas SIM/NAO guardam `[SIM,NAO]` duas vezes). H-GDICT promove a um **dict unico no
header, compartilhado** entre colunas.

| ID | Hipotese | Status | ref |
|---|---|---|---|
| H-GDICT-01 | **Dicionario global no cabecalho**: 1 tabela de unicos no header, todas as colunas referenciam por indice global (dedupe cross-column da tabela). = "cross-column dict" (O-FMT-06/07). | **B1 caracterizado** (2026-06-21, [lab](../../2026-06/2026-06-21/2026-06-21-gdict-caracterizacao/result.md)): GANHA no regime **same-domain-refs** (colunas que referenciam o mesmo dominio: origem/destino, de/para, source/target, FK repetida), **−19.2% textual** + lazy cross-col le' o dict 1x. PERDE em disjunto/entidade (+91%) e partial (+78%) -> **hibrido V2** (dicts por grupo) captura o ganho e evita a perda. **Brotli NAO e' gate** (incompativel com lazy, correcao owner). **B1 PASSA em dado real** (Etapa 5): SNAP ca-GrQc grafo from/to **−19.3% textual** (cruza 15% com 2 cols); OpenFlights airport src/dest −4.6%/−6.6%; lazy cross-col le' dict 1x. Ganho escala com K/N e nº cols same-domain. → ir pro **B2** (#TCF.8 opt-in + hibrido V2 + ADR + GATE). | [lab B1](../../2026-06/2026-06-21/2026-06-21-gdict-caracterizacao/) + [estudo](../2026-06/rle-familia-estudo.md) |

**Quando ganha**: colunas que compartilham valores (SIM/NAO, UFs, codigos, enums), paga a tabela 1x
em vez de N. **Sinergia com lazy** (H-QUERY): dict no header = leitura unica. **Quando perde**:
colunas com value-sets disjuntos pagam indice global mais largo sem dedupe, medir o net (overlap com
V2-B per-column). **Distinto de**: V2-RLE-STREAM (RLE no stream, Pacote 11-bis) e H-CODEBOOK-01 (dict
EXTERNO/versionado; este e' INTERNO ao blob). Perguntas: quanto de compartilhamento compensa? indice
global largo vs tabela compartilhada (net)? engine e GATE.

### Pacote 11-quater: Referencia / indice (H-REF, pre-requisito do H-GDICT, owner 2026-06-19)

**O problema fundamental por tras do GDICT**: como representar a REFERENCIA (o indice do dict) de
forma compacta, global e sem colidir com o dado. Resolver isto -> GDICT sai como corolario. Apanhado
completo (ancorado no encoder real) em [`dict-referencia-hipoteses.md`](../2026-06/dict-referencia-hipoteses.md).
Fatos verificados 2026-06-19: `^N` ja' e' indice de dict (1-based first-seen); ha' DOIS sistemas de
ref (tcf `^N` decimal com escape de digito vs V2-B base-94 separado); ambos resetam por coluna.

| ID | Hipotese | Status | ref |
|---|---|---|---|
| H-REF-01 | Unificar os dois sistemas de referencia (reusar `^N` / atom-IDs, nao recriar no V2-B). | aberta (plano) | [doc](../2026-06/dict-referencia-hipoteses.md) |
| H-REF-02 | Indices GLOBAIS/continuos (escopo do blob, nao da coluna) -> habilita dedup cross-column (= H-GDICT). | aberta (plano) | [doc](../2026-06/dict-referencia-hipoteses.md) |
| H-REF-03 | Alfabeto de referencia **livre-de-conflito** automatico (pre-pass acha chars ausentes -> zero escape de digito). Liga a H-INTRA (escape come o ganho). | aberta (plano; **estudar 1o**, barato) | [doc](../2026-06/dict-referencia-hipoteses.md) |
| H-REF-04 | **Modulacao** de modo string<->indice (marcador de MODO amortizado, estilo shift-in/shift-out) em vez de marcar cada ref. | aberta (plano) | [doc](../2026-06/dict-referencia-hipoteses.md) |
| H-REF-05 | Indice de largura minima / curto pros frequentes. **CUIDADO**: encosta em entropy-coding, tende a sumir sob brotli. | aberta (plano, baixa) | [doc](../2026-06/dict-referencia-hipoteses.md) |

**Caveats** (no doc): medir INCREMENTO sobre o `^N`/seq-RLE existente (overlap); testar sob brotli
(esquema textual some); **mas** o payoff do global/GDICT tem componente ESTRUTURAL (dedup + dict no
header pro lazy) que nao e' so' bytes. Tudo #TCF.8 + GATE. Ordem: H-REF-03 -> H-REF-02+H-GDICT -> resto.

> **Lente "graus de entrega" do pre-filtro (owner 2026-06-24)**:
> [`2026-06-24-0034-filtros-graus-de-entrega.md`](../2026-06/2026-06-24-0034-filtros-graus-de-entrega.md): espectro
> otimizar-formato -> bypass; 3 tiers de ONDE o dict mora (V2-B in-blob / B1 cross-dict shared /
> **H-CODEBOOK out-of-blob universal** = "dict roubado" p/ tipos notorios). Veredito: graus 1-2
> welded (ADR-0015), enumerated in-blob refutado, spec-dict universal = nicho payload-minusculo
> NAO-MEDIDO + passivo forward-compat duro. Timing: depois do #TCF.8 chegar via B2 cross-dict
> (que tem ganho medido), por carona. Eixo VELOCIDADE (valor limpo->encode rapido) = lacuna real.

> **O MECANISMO do tier B1, registrado pelo owner em 2026-08-31 (alvo 2.0)**: uma classe TCF
> **multi-instancia** que ACUMULA entre transmissoes. Hoje o tier B1 esta' registrado como
> "onde o dict mora"; falta o objeto que o segura. A ideia: em vez de cada transmissao
> descobrir o dicionario do zero, uma sessao acumula blocos e dicionarios e os REUSA entre
> varias transmissoes que compartilham a mesma classe.
>
> O argumento do owner: *"via de regra, boa parte de transmissoes formatadas compartilham
> muitos dados comuns com frequencia, e eles nao precisariam ser descobertos toda hora por
> sessao"*. E' a mesma economia que o `@dict` faz DENTRO de um blob, aplicada ENTRE blobs.
>
> O que isso muda em relacao ao B1 como esta' escrito: o B1 fala do tier (o dict mora fora do
> blob); isto fala do CICLO DE VIDA (quem guarda, por quanto tempo, e como as duas pontas
> concordam sobre qual dicionario esta' em uso). As duas pontas terem de concordar e' o
> problema dificil, e e' o que empurra pro 2.0: um blob que depende de estado externo deixa de
> ser auto-contido, que e' invariante do `.8` (ADR-0034, e a direcao "contrato externalizado"
> de 2026-07-16 ja' discute o preco disso com assinatura fail-loud).
>
> **A MAGNITUDE, corrigida pelo owner (2026-09-01)**: nao e' acumulo DENTRO de uma sessao, e'
> buffer/cache ENTRE sessoes diferentes. O argumento: *"o universo de conversas, provavelmente,
> seriam os mesmos, poderiamos ter containers por assunto ou contrato"*. Ou seja o dicionario
> nao pertence a uma conexao: pertence a um ASSUNTO, e sobrevive a ela.
>
> Isso REPOSICIONA o item no espectro dos 3 tiers acima, em vez de so' aumenta-lo. Ele nao e' o
> B1 (dict compartilhado dentro de um escopo de transmissao) nem o H-CODEBOOK (dict universal
> por tipo notorio, "roubado" de fora): e' um tier INTERMEDIARIO, um dict de escopo NOMEADO
> (assunto/contrato) que persiste entre sessoes. A diferenca para o H-CODEBOOK e' que este
> APRENDE do trafego e serve um dominio especifico, enquanto o codebook nao aprende nada e serve
> tipos conhecidos de antemao.
>
> As perguntas que isso abre, nenhuma respondida: quem NOMEIA o container e como as duas pontas
> concordam no nome; o que acontece quando um lado tem o container e o outro nao (o fail-loud da
> direcao "contrato externalizado" e' o candidato natural); invalidacao e versao do container
> (um dict que muda enquanto blobs antigos ainda o referenciam); e se o ganho paga, porque dict
> compartilhado so' rende quando o trafego do assunto de fato repete, e isso se responde com
> corpus, nao com sintetico.

> Sem lab e sem medicao. Registrado para avaliar, nao para fazer.
>
> **ADENDO 2026-09-21 (nao e' do owner; e' registro do que foi medido depois).** O paragrafo
> acima segue valendo como registro da ideia. Duas coisas mudaram de estado em 2026-09-20:
>
> 1. **O teto foi medido**, pela primeira vez: soma dos encodes independentes contra o encode
>    do concatenado, que e' limite inferior de qualquer esquema com dicionario partilhado. Em
>    duas fontes reais, de −76,1% a −31,5% conforme o tamanho da transmissao, e o ganho CRESCE
>    quando o payload encolhe, o oposto do primo intra-blob. E' teto, nao ganho: um esquema real
>    ainda paga moldura por blob.
> 2. **O teto nao e' exclusivo do formato**, e isto responde em parte a ultima pergunta acima
>    ("se o ganho paga"). O concorrente de uso geral tambem treina dicionario: medido com um de
>    cada lado, o TCF ganha em parte dos casos e perde em outra. O que decide e' quanto
>    vocabulario se repete entre transmissoes, nao o formato. Logo a pergunta do corpus, que o
>    owner ja' tinha escrito, e' mesmo a decisiva.
>
> Numeros, gates e ressalvas em `T-PERF-BORDAS-E-MODOS-09`. Segue sem lab proprio e sem
> trabalho aberto; o que mudou foi a categoria, de ideia para regime de uso declarado.

---

## Pacote 12: Lazy/queryable view (registrado 2026-06-16, alvo pre-1.0)

**Origem**: owner, a partir da secao "consultar quase sem descomprimir" (1.0). Ideia: conectar
ao blob TCF e so' descomprimir o necessario quando um agregador e' puxado, descompressao
SELETIVA por coluna e por linha (filtro). Tese central da 1.0. **PoC pronto** em
[`2026-06-16-lazy-query/`](../../../old/welded/2026-06-16-lazy-query/) (`LazyTCF`, reusa decoders core
byte-exato; `where('cidade','SP').sum('valor')` toca so' `cidade`+`valor`). FORA de src/tcf.

| ID | Hipotese | Status | ref |
|---|---|---|---|
| H-QUERY-01 | **View lazy** sobre o blob: `count/sum/min/max/avg` + `where`, com decode por coluna sob demanda (column pruning) + por linha no filtro. Um `decode()` ou gzip/brotli por cima materializaria tudo antes de qualquer conta; o lazy materializa so' o referenciado. | **confirmada-conceitual → PROMOVIDO AO CORE** `../src/tcf/view.py` (T-CODE-LAZY-VIEW-PROMOTE, 2026-06-21; `from tcf import view`; L1-L5). Read-only, le #TCF.7/8; NAO e' versao de formato. (era gadget `scripts/tcf_lazy/`.) | `../src/tcf/view.py` + `../docs/reference/lazy-view.md`; PoC `old/welded/2026-06-16-lazy-query/` |
| H-QUERY-02 | **Agregar runs sem expandir**: somar/contar `*N|` (RLE) e `*N+delta|` (seq-RLE) lendo o marcador, sem materializar a sequencia. Leva o pilar de explicabilidade ao agregador. | **REFUTADA pro modo-tcf** (runs entrelacados, verificado); vive no dict/raw via L3. Aberta so' como leitura de runs em layout `sort_by` (= L5/offset-map, ver H-QUERY-04 E4). | lazy.py NOTAS |
| H-QUERY-03 | **SQL na camada lazy**: o SQL gerado pela tool LLM->SQL (gadget spin-off, T-RECOVER-LLM-SCHEMA-MODE) roda sobre a view lazy. Integracao LEVE, sem dependencia dura. | aberta (baixa, spin-off) | tools_plan (ROADMAP.md) |
| H-QUERY-05 | **Projecao/filtro de UMA coluna inter-compression como caso de 1a classe** (owner 2026-07-17): `select(col)`+`where(col,pred)`, extrair/filtrar UMA coluna sem materializar as outras, e' operacao DISTINTA (e mais simples) do agrupamento (o sofisticado). Owner: "a gente so' nao viu isso ainda". **NAO e' recurso faltante** (ja' e' o L1/base de H-QUERY-01, welded em view.py: column-pruning + pushdown no stream de indices `@dict`); e' MOLDURA CONCEITUAL, nomear projecao+predicado-de-coluna separado do group-by. A view cobre `#TCF.8M`, single-column e `#TCF.8H` retangular; aninhado, ragged e campo opcional continuam fora porque nao formam tabela retangular. Formalizar o pushdown explicito e' H-QUERY-04. | **capacidade JA welded** (view.py); moldura registrada | `../src/tcf/view.py` + H-QUERY-04 |
| **H-QUERY-04** | **Decode-como-DAG + decode parametrizado + indices escondidos** (design 2026-06-17, owner). Decode = DAG de 5 nos; corte minimo por query so' em `@dict`/raw (tcf entrelacado = fallback total, limite fundamental). Decode unificado = super-metodo `execute(projection,where,agg)` no GADGET (pushdown onde o modo permite); NAO mexer em `decode()` core. Indices escondidos pra grouping: **derivavel > {in-file inerte / sidecar `.tcfx`} > formato**, NUNCA in-blob por default. | **DESIGN FEITO** ([nota](../2026-06/hquery01-decode-dag-indices-design.md)). Plano em fases A/B/C + transversal (ex-E1-E6), barato no gadget (zero core). | `hquery01-decode-dag-indices-design.md` |
| H-QUERY-04b | **Unificacao nao-dura** (owner 2026-06-17): NAO perseguir um `decode()` unificado (juntar numa funcao = lumping, falsa unificacao). Fazer cada operacao por si -> otimizar -> **fatorar o comum** (primitivas `tabela`/`ids_por_posicao`/`valor_em`/`count_estrutural`); `execute()` = orquestrador fino, nao monolito. Sucesso medido por reuso real, nao "tudo numa funcao". | aberta (design) | nota §9.1 |
| H-QUERY-04c | **Paralelismo por coluna**: colunas sao nos independentes do DAG -> filtrar por A + agrupar por B = sub-planos paralelos, join POSICIONAL (row-alignment). Indice auxiliar = aceleracao LOCAL opcional de um sub-plano, nunca dependencia. | aberta (design) | nota §9.2 |
| H-QUERY-04d | **Indice in-file (meio-termo)** + perfil de uso: marcadores no `.tcf` inertes ao CODEC (zero impacto em compressao de coluna; `decode()` ignora -> RT lossless) mas detectaveis pelo PARSER (flag no magic + size explicito na ultima coluna -> toca spec, < chunking). Decisao de indice por PERFIL: transmissao online = SEM indice (mata compressao, derivavel no receptor); at-rest repetido = sidecar OU in-file; default = **index-on-arrival** (gerar local, nunca transmitir). | aberta (design) | nota §9.3-9.5 |
| H-QUERY-04e | **Fundir filtro e agregacao numa passada** (owner 2026-08-25): hoje `where(...).group_count(col)` faz duas varreduras, uma pra montar os indices e outra pra agrupar. A pergunta: os dois sao complementares, ou existe um caminho fundido (`group_count` com filtro embutido) que percorre uma vez so'? Vale tambem pro `dropna` por filtro, que e' o caso de uso documentado. Hoje a superficie ja' aceita `idx` internamente nas quatro agregacoes, entao a fusao seria de EXECUCAO, nao de API. | aberta (otimizacao) | decidido: funcionalidade primeiro, medir no .9 |
| H-QUERY-04f | **Acesso a' LINHA i sem ler as anteriores, e o remapeamento entre colunas** (owner 2026-08-25): *"se a primeira coluna for filtrada/ordenada para grupo, as chaves poderiam 'pular' nas outras colunas por mapeamento logico"*. MEDIDO: o corpo `@dict` e' tabelinha de K mais stream de LARGURA FIXA, entao a linha i sai por aritmetica (`offset = i * width`), O(1), sem tocar as outras. Provado: 5 posicoes de 2000 lidas com **0 bytes decodificados**. Vale igual no denso (`offset = i * w bits`). No `raw` e' O(i) (achar o i-esimo LF). No **core e' IMPOSSIVEL**: as refs do OBAT sao resolvidas em sequencia, e ler 1 posicao construiu 2000 valores. CONDICAO que a hipotese expoe: o remapeamento so' paga se as OUTRAS colunas cairem em dict/denso, e isso e' decisao do ENCODER, nao do consumidor. Liga direto no P6 de `T-STUDY-USE-PROFILES` (a intencao de consulta influenciando a escolha de modo). Distinto do V2-K do ADR-0018, que e' seek por COLUNA. | aberta (medida, sem weld) | lab 2026-08-25-0600-ordenar-e-remapear |
| H-QUERY-04g | **Ordenar o RESULTADO de um group_by nao e' o mesmo que ordenar linhas** (2026-08-25): as chaves ja' vieram do group_by, sao K, e `sorted` sobre elas le' ZERO byte a mais (medido: 6202 B com e sem, diferenca +0). Nao precisa de API: o consumidor ordena o dict. O caro e' ordenar LINHAS, que e' H-QUERY-04f. Misturar as duas e' o que faz "ordenar" parecer caro sempre. | **resolvida-sem-codigo** | mesmo lab |
| H-QUERY-04h | **O filtro nao estreita o trabalho a jusante** (medido 2026-08-25): `where(f,'sim').group_sum('g','v')` constroi 6000 valores quer o filtro guarde 1% ou 100% das linhas. O `_group_agg` faz `self._col(col)` e SO' DEPOIS aplica os indices, entao a coluna e' materializada inteira antes do corte. Vale pra toda a familia: `.sum()` 4000, `.group_count()` 4000, `.select()` 4000, todos independentes da seletividade. A intuicao (filtrar antes barateia o que vem depois) NAO se confirma hoje. O conserto e' ler so' as posicoes filtradas, que o stream de largura fixa do `@dict` permite por aritmetica (`offset = i * width`), e e' o mesmo mecanismo do H-QUERY-04f. | aberta (medida, sem weld) | lab 2026-08-25-0700, `2-graus.py` |
| **H-QUERY-06** | **Sub-TCF por RECORTE: derivar um blob filho do pai sem `decode` e sem `encode` das N linhas** (owner 2026-08-25: *"extrair um tcf derivado do original pelos filtros (...) decompor um subtcf sem fazer decode,encode, ou view,encode novamente"*). **VIABILIDADE PROVADA NO DOMINIO `#TCF.8M`, COM INDICES VALIDOS E PROJECAO NAO VAZIA**: `raw` recorta por linha, `@dict` fatia o stream e poda a tabelinha de K, `%split` preserva o template e recorre na sub-tabela; o header so' tem os sizes hex reescritos. Core (`tcf`) e' entrelacado = fallback. Podar `@dict` recodifica K, e o fallback recodifica a tabela: a claim e' evitar `decode`+`encode` das N linhas quando a estrutura permite, nao "zero encode". O derivado rapido nao e' necessariamente byte-canonico. | **viabilidade PROVADA, nao welded**; [ticket publico de execucao](../../../../../tickets/T-CODE-VIEW-SUBTCF-RECORTE.md) delimita as bordas. [Lab 1000](../../2026-08/2026-08-25/2026-08-25-1000-subtcf-por-recorte/) prova as primitivas; [lab 1100 `.8M` de uma coluna](../../2026-08/2026-08-25/2026-08-25-1100-recorte-single-col/) prova que poda e' requisito de correcao, **nao a rota single-column real**; [lab 1200](../../2026-08/2026-08-25/2026-08-25-1200-mecanismo-do-recorte/) fecha a peca (20/20 + composicao; rapido em 13/20; diferencial valido 400/400; mediana de bytes +0,0% apos RT). Auditoria de borda: indice fora da faixa/negativo corrompe `@dict`, `cols=[]` gera wire invalido, ordem pedida se perde, single-column real levanta e `.8H` so' cai no fallback. | H-QUERY-05 (projecao) + H-QUERY-04 (pushdown) |
| **H-QUERY-07** | **A consulta fecha sobre BLOB, nao sobre dataset** (owner 2026-08-25: *"ao inves de sair sempre um dataset das views, o objeto intermediario pode ser o blob compactado; ou a view fica latente, por ser lazy, e so' na hora que eu pedir pra sair dataset ou blob"*). Hoje toda consulta termina em valores Python. A ideia e' a view continuar LATENTE ate' o pedido terminal, e existirem DUAS saidas: `to_dataset()` (expande) e `to_tcf()` (recorta, H-QUERY-06). Consequencia: consulta encadeada nunca materializa o intermediario, e `view(view(b).where(...).to_tcf())` fecha o ciclo. Depende de H-QUERY-06 pro lado blob. **A ESTUDAR** (owner: *"nao sei... temos que estudar isso"*): onde o plano latente para de valer (agregador precisa dos valores), e se latencia dupla confunde a superficie. | **registrado, nao estudado** | H-QUERY-06 (recorte) + H-QUERY-04 (decode-como-DAG: o plano latente E' o DAG) |

**Principio transversal H-QUERY (owner 2026-08-26): a `view` e' oportunista no CUSTO,
nao na RESPOSTA.** Buscar a maxima resposta pela menor evidencia suficiente, na ordem que
o modo permitir: header -> estrutura compacta -> K unicos/stream -> posicoes e colunas
pedidas -> materializacao -> fallback. Um atalho so' existe se concordar com o oraculo; se
a menor rota ainda nao foi demonstrada, vai para lab/`.9`, nao vira heuristica. O mesmo
vale para `to_tcf`: projetar antes de tocar, recortar antes de decodificar, e fazer fallback
no menor nivel seguro. No `.8` fecham correcao e contrato; fusao, pushdown e novas rotas
ficam no ciclo de otimizacao. Owners publicos: `DECISAO-GROUPING-SEMANTICA` e
`T-CODE-VIEW-SUBTCF-RECORTE`.

**Etapas segmentadas (barato, incremental)**:
- **L1** column pruning + agregadores (`count/sum/min/max/avg` + `where`): **PoC OK**.
- **L2** quantificar a venda (memoria/latencia): medido, "qtd comprada por um usuario"
  (`where(CustomerID=X).sum(Quantity)`) toca **7.9%** do blob (online-retail 5k, 8 col);
  `count()` 0.2%; vs `decode()` 100%. (`lazy_query_dimensions.py`).
- **L3** **FEITO (via dict/raw)**: `nrows`/`group_count` contam/agrupam sem expandir as N
  linhas, dict (`@`) = tamanho do stream + tally da tabelinha; raw = nº de `\n`. Ex.:
  `group_count('education')` em 5k materializa 5%. **ACHADO**: agregar `*N|` direto no modo-tcf
  NAO e' separavel (OBAT+HCC entrelacam valor com refs; invariante de contagem falhou em IDs;
  0 colunas tcf clean-numeric) -> o ganho limpo vive no dict/raw; tcf/split caem em fallback.
- **L4** **FEITO**: `where` sobre coluna `@` varre so' o stream de indices (compara id;
  value/pred avaliados nos K unicos), sem decodar os N valores. Encadeado (AND) le so' as
  posicoes ja' filtradas. Ex.: `where(workclass='Private')` em 5k toca 5% e nao cacheia a coluna.
- **L5** **FEITO**: `encode(table, sort_by=key)` agrupa (chave vira runs `*N|` contiguos) ->
  `group_ranges(key)` da' `{valor:(inicio,fim)}` e `agg_by(key,col,op)` faz group-by por SLICE
  (o "qtd por usuario": `agg_by('CustomerID','Quantity','sum')` == group-by manual, verificado).
  **Trade-off de compressao medido**: ordenar ajuda onde a chave correlaciona (adult education
  90%, -10%) e pode piorar onde outras colunas estavam bem ordenadas (online-retail CustomerID
  +2.3%). Ganho de latencia da query sempre presente. **L1-L5 funcional fechado.**

**E' versao de formato?** (pergunta do owner): **lazy-view NAO** (le o `#TCF.7` existente; gadget);
**L5 via `sort_by` NAO** (order-free, welded), vira versao so' se for **modo de layout novo**.

**Notas**: (1) promover de PoC a gadget (camada externa que le o blob; nao precisa entrar em
src/tcf). (2) Conecta com V2-K (disco zero-copy/column-pruning) no plano binario futuro e com a
tool LLM->SQL (H-QUERY-03). (3) Lab: `2026-06-16-lazy-query/` (result.md). Visao por tier em
[`ROADMAP.md`](../../../../../ROADMAP.md).

**Expansao H-QUERY-04 (design 2026-06-17, revisado pelo owner)**: tudo no gadget (zero src/tcf),
sequencia FAZER-cada -> OTIMIZAR -> FATORAR-o-comum (unificacao bottom-up, nao monolito):
- **Fase A** caminhos minimos por operacao (count/group/where/agg/select por modo) + QueryPlan
  explicito (lista nos tocados + corte por coluna antes de decodar).
- **Fase B** otimizar cada caminho + paralelismo por coluna (sub-planos independentes, join
  posicional); indice auxiliar = aceleracao local opcional.
- **Fase C** fatorar primitivas comuns (`tabela`/`ids_por_posicao`/`valor_em`/`count_estrutural`);
  `execute(projection,where,agg)` = orquestrador fino sobre elas; RT vs `decode()`.
- **Transversal (indices, por perfil)**: deriváveis on-the-fly (min/max dict zone-map 0 B + manifest)
  + offset-map via `seq_rle_runs`. Persistido (in-file trailer vs sidecar `.tcfx`) so' gated por
  medicao real-world, sob modelo **index-on-arrival** (gerar local, nunca transmitir). Knob
  `prefer_dict_cols` opt-in.
Adiar: indice in-blob/chunking/footer (= #TCF.8, ADR+GATE) e redesign OBAT/HCC (viola single-pass).
Detalhe + tabelas (DAG, cortes, custo de compressao, indices, in-file vs sidecar) em
[`hquery01-decode-dag-indices-design.md`](../2026-06/hquery01-decode-dag-indices-design.md) §1-9.

---

## Pacote 13: Split como GRUPO no meta (registrado 2026-08-17, alvo .9)

Origem: critica arquitetural do owner ao reestudar o split (2026-08-17): *"nao faz
sentido criar um #TCF no meio... e' mais facil pensar que sao realmente duas colunas,
so' que indicar algo no header pra dizer que as duas sao um grupo de uma coluna so'"*;
preocupacao com "um IF bem grande em vez de reaproveitar tudo que ja' esta' pronto".

| ID | Hipotese | Status | Evidencia |
|---|---|---|---|
| H-13-01 | Campos do split como colunas REAIS do meta com marca de grupo (`&<nf><template>=<nome>` + nf colunas anonimas) eliminam a recursao (#TCF.8M aninhado, sub-header, moldura ntmpl, nomes c0..cN) sem perder byte | **confirmada-empirica em MOCK** (dirty) | lab `2026-08-17-1600-split-como-grupo-no-meta`: RT nos 2 formatos, grupo MENOR em 4/4 casos (-16 a -21 B), decoder do mock reusa `_decode_raw_body`/`_decode_v2b`/`decode` sem primitiva nova |
| H-13-02 | A forma-grupo destrava fatiamento por CAMPO na linha 1 (view/decode paralelo alcancam os campos; hoje o slot e' caixa-preta, view.py:232,:438 "exige decode"/"cai em fallback") | confirmada-conceitual (plano de fatias demonstrado no mock; view nao foi ligada nele) | mesmo lab |
| H-13-03 | Encoder streaming pro split: nucleo encoda enquanto avaliador PARALELO decide o momento de forkar em N colunas | aberta, com DESENHO escrito | `notas/2026-08/2026-08-17-2400-h-13-03-encode-streaming.md`. 3 saidas pro prefixo ja' emitido (S1 re-emitir · S2 fronteira de pulso · S3 contrato declarado=H-13-04), 4 medicoes (M1 posicao decidivel · M2 custo de errar · M3 PICO DE MEMORIA do buffer, **pode matar a hipotese, vem primeiro** · M4 taxa de sujo real), e um RISCO DE DESENHO: o avaliador paralelo introduz nao-determinismo, e o projeto tem gates byte-canonicos -> o fork tem de ser deterministico POR CONSTRUCAO |
| H-13-13 | **FECHADA 2026-08-20 -> ticket `T-FMT-CONTRACT-SIGNATURE`**. Medido: de TODOS os kwargs de `encode`, exatamente DOIS produzem wire cujo decode NAO devolve a entrada, `drop_names` (perde os nomes, devolve posicional) e `sort_by` (reordena as linhas), e NENHUM declara isso no wire. O `sort_by` e' o pior: o header fica BYTE-IDENTICO ao normal, logo um wire ordenado e' indistinguivel de um integro. Os demais (`min_header`/`stamp`/`fallback`/`layers`/`min_len`/`parallel`) mudam a representacao mas o decode devolve o original. Assinatura de 4 chars (blake2s->base36, 36^4~1,68M) custaria 4 B/wire. **ATUALIZADO 2026-09-01 (0.8.4)**: duas frases desta medicao cairam, e a que sobrou ficou mais forte. (1) Nao sao mais DOIS kwargs: so' o `drop_names` produz wire cujo decode nao devolve a entrada SEMPRE. O `sort_by` produz AS VEZES, porque o ADR-0050 o tornou candidato: com o proprio exemplo desta linha, `{'nome':[...],'uf':[...]}`, `encode(t)` e `encode(t, sort_by='uf')` dao o MESMO wire de 45 B e o decode devolve `t`. (2) O `sort_by` nao "reordena as linhas": ele AUTORIZA reordenar, e o encoder so' reordena quando isso encolhe. (3) A parte que NAO caiu e' a pior: o wire ordenado continua byte-indistinguivel do integro, e o ADR-0050 mexeu na FREQUENCIA do reordenamento, nao na VISIBILIDADE dele. A pergunta do ticket mudou de "como avisar que reordenei" para "como avisar que POSSO ter reordenado", que e' um bit CONDICIONAL e nao um carimbo fixo (Q6 do ticket). E o escopo do `drop_names` DOBROU: a mesma perda de nomes acontece agora no `#TCF.8R` (`encode(regs, drop_names=True)` volta `[{'0':...},{'1':...}]`), entao a assinatura e' dos NOMES e nao da familia (Q7). | **fechada (virou ticket), premissa parcialmente refutada 2026-09-01** | `tickets/T-FMT-CONTRACT-SIGNATURE.md`; precedente que ja' faz certo: nature `:id` + `_resolve_header_spec` (decoder.py:62-79) |
| H-13-04 | **CONFIRMADA-EMPIRICA EM MOCK 2026-08-20**: o template DECLARADO decide o MESMO que o gate global (G1 6/6), decide SEM ver o resto (G2 7/7) e recusa dica errada NO 1o VALOR (G3 1/1) | **confirmada-empirica (mock)** | lab `2026-08-20-2300`. RESSALVA: a economia NAO e' varredura (G4 = -0,2% -- os dois olham todo valor); e' BUFFER/ponto de emissao. Eu medi a metrica errada, 3a vez na sessao. Falta medir LATENCIA AO 1o BYTE e BUFFER RETIDO |
| H-13-14 | O gate do split olha SEPARADORES, nao LARGURA de digitos, `'(0) 0'` e `'(47) 99813942'` tem o MESMO template, entao dado sujo PASSA no gate | **confirmada-empirica** | mesmo lab; CORRIGE o lab `2145` (eu tinha dito que o gate recusaria a coluna por 1% de sujo). Quem sofre com largura e' a NATURE (b85 fixo), nao o gate, sao criterios DIFERENTES |

| H-13-05 | O grupo e' um COMBINADOR da mesma familia do `.8H` (`{` aninha · `#:[` conta · `?:` mascara · `\|…\|` CONCATENA), logo o `.8H` ganha o efeito do split ESTRUTURALMENTE, sem slot de modo na folha | **confirmada-empirica em MOCK** | lab `2026-08-17-1700`: decomposto e ORTOGONAL ao candidato, A (raw/dict) -3,0 a -14,0% · B (GRUPO isolado) **-11,7 a -25,4%**; B > A em 3 de 4 casos. Decoder reusa `_decode_raw_body`/`_decode_v2b`/`decode`; o combinador e' 1 linha |
| H-13-07 | O CORPO do grupo e' BYTE-IDENTICO ao de N colunas independentes num `.8M` comum; a unica diferenca do wire e' o MARCADOR no cabecalho (9-11 B, CONSTANTE em n) | **confirmada-empirica em MOCK, 4/4** | lab `2026-08-17-1800`: comparado contra o `encode` PUBLICO. Trabalho real que sobra = (1) tecnica do split [ja' existe], (2) o marcador [unico item novo], (3) a juncao no decode [1 linha] |
| H-13-08 | As duas perspectivas do owner, (a) multi-col + indicador de juncao, (b) hierarquia de uma coluna com N dentro, produzem o MESMO corpo; a escolha e' de GRAMATICA do meta, nao de mecanismo (logo pode ser adiada sem custo de arquitetura) | **confirmada-empirica em MOCK, 4/4** | mesmo lab; RT nas duas com o MESMO decoder generico |
| H-13-06 | **CONFIRMADA-EMPIRICA EM MOCK 2026-08-17**: a composicao grupo x array e' ORTOGONAL, `count`, `emask` e mascara de campo ficam BYTE-IDENTICOS; so' a coluna de ITENS vira N colunas | **confirmada-empirica (mock)** | lab `2026-08-17-2100`: 9 casos, F1=0 F2=0 F3=0, RT 9/9. As 3 recusas do gate (A4 todos-vazios, A8 nao-uniforme, A9 item-unico) sao LIMPAS. Premissa antiga ("os N campos compartilham a contagem") era ERRADA. NAO exercitado: F4 (ordem DFS/ultima-sem-size), A7 (array-em-array), e GANHO (o lab mede composicao, nao byte) |
| H-13-11 | **CONFIRMADA-EMPIRICA EM MOCK 2026-08-17**: array-EM-array com grupo na folha, as contagens de TODOS os niveis (`count`/`count1`/`count2`) ficam byte-identicas | **confirmada-empirica (mock)** | lab `2026-08-17-2200`: 6 casos ate' 3 niveis, F1=0 F2=0 F4=0, RT 6/6 |
| H-13-12 | **F4 FECHA**: com N colunas de grupo, a ULTIMA das N omite o size e o decode fatia ate' EOF, a regra "ultima coluna omite size" nao precisou de excecao | **confirmada-empirica (mock)** | mesmo lab: ultima entrada `item.c1:!` (2 campos) / `item.c2:!` (3 campos) |

| H-13-09 | PREVALENCIA: o split VENCE em 20,2% das colunas do corpus (40/198) e responde por 15,3% dos bytes, nao e' mecanismo de nicho | **confirmada-empirica** | lab `2026-08-17-1900` (Shaper, 24 tabelas/9 datasets, seed=42, vol=4000). Ordem: tcf 59 cols/59,4% · split 40/15,3% · dict 77/12,9% · raw 22/12,4% |
| H-13-10 | O ganho de BYTE do grupo no `.8M` e' desprezivel (-0,024% do corpus; -18 a -53 B por coluna, CONSTANTE em n), mas sem regressao em 100% das colunas medidas | **confirmada-empirica** | mesmo lab. Consequencia: o argumento do grupo NAO e' byte no `.8M`; e' (a) o `.8H` ganhar split estruturalmente (-11,7 a -25,4%, lab 1700), (b) view/paralelo alcancarem os campos, (c) sumir redundancia de 100% |

**Custo real do esforco** (medido): nao e' o codigo, sao 3 ajustes pequenos (`split.py:48-56`
para de embrulhar; marcador no meta = unico item novo; juncao = 1 linha) sobre 7 mecanismos
reusados sem tocar. O caro e' o RE-PIN: muda 40/198 colunas e 15,3% dos bytes -> D17a e
real-world mudam, exige ADR (ADR-0024 git-as-compat).

**ESTADO DO PACOTE (2026-08-17, fim do dia)**: o plano de `notas/2026-08-17-2000` esta'
FECHADO, A1-A10 (lab 2100) e A7+F4 (lab 2200). Confirmadas em mock: H-13-01, 02, 05, 07,
08, 09, 10, 06, 11, 12. NENHUMA falsificacao disparou em 15 casos. Seguem ABERTAS: H-13-03
(encode streaming c/ avaliador paralelo), H-13-04 (dica/spec de template), F5 (o gate real
e' global? o mock e' global por construcao), e o GANHO no contexto de array (os labs 2100/
2200 medem COMPOSICAO, nao byte, datasets de 1-4 registros).

**Recomendacao registrada**: `.9`, e pelo `.8H` PRIMEIRO. Como o corpo e' identico nas duas
gramaticas (H-13-08), da' pra soldar o combinador no `.8H` e decidir depois se o `.8M` migra,
sem retrabalho. BLOQUEADOR antes de qualquer weld: H-13-06 (grupo x array).

Alvo: **.9** (reorganizacao logica/legibilidade pro port; muda wire de toda coluna split
-> re-pina D17a/real-world com ADR). NAO abrir weld agora.

**Nota de convergencia (2026-08-17)**: o H-13-05 amarra este pacote ao gap do `.8H` medido no
lab `2026-08-17-0400` (+23,0%, 100% explicado pelo candidato unico). Sao DUAS rotas para o
mesmo gap, slot de modo na folha (a que eu propus) vs combinador de grupo (a do owner), e a
medicao mostra que **nao competem**: uma abre candidatos, a outra muda a estrutura da folha.

## Pacote 16: LLM gera a query, e o schema casa com ela (registrado 2026-08-31)

Origem: owner 2026-08-31, ao decidir o destino dos acessorios. O `src/llm_query/` NAO sai da
superficie: ele **sera' redesenhado**, e o foco declarado e' *"passar alguma consulta pra
alguma LLM e ela devolver uma query SQL que satisfaca"*. O retorno a ele fica **entre o `.9` e
o `1.0`**, depois de o TCF sossegar.

Duas coisas ainda NAO decididas, e as duas estao registradas como abertas de proposito:
se ele vira **projeto proprio** ou segue como auxiliar, e o mesmo para o lado de schema. O
owner disse que os dois **casam**, entao a decisao provavelmente e' uma so' para os dois.

| ID | Hipotese | Status | Onde testar |
|---|---|---|---|
| H-LLMQ-01 | O par natural do gerador de query e' o **perfilador de schema**, nao o formato: a LLM precisa do SCHEMA para escrever SQL que satisfaca, e e' o perfilador que produz schema. Se isso se confirmar, o spin-off e' UM (schema + query), nao dois | aberta | o proprio redesenho; a fronteira ja' esta' desenhada no estudo de 2026-08-31 (o profiler propoe schema declarado, alguem aprova) |
| H-LLMQ-02 | O TCF entra nesse fluxo como **payload**, e nao como participante: a LLM le' schema e pergunta, e o executor roda a query contra o dado. Se for isso, o acoplamento com `src/tcf` e' de uma direcao so' e o spin-off nao arrasta o core | aberta | medir no redesenho: quantas chamadas do llm_query tocam `tcf` de fato |
| H-LLMQ-03 | O estado atual e' inservivel como base: `from tcf import EncodeConfig` levanta `ImportError` (API de era anterior), e nao ha' teste vivo. Redesenhar sai mais barato que reparar | **confirmada-conceitual** (medido 2026-08-31: import quebrado, 0 testes vivos) | o reparo nao foi tentado, e nao deve ser: o owner ja' declarou redesenho |

**Fica na superficie ate' la'**, por decisao explicita do owner. E' a excecao consciente ao I1
neste ciclo: o codigo esta' quebrado e sem teste, mas ele e' o ponto de partida de um trabalho
declarado, e nao residuo. Isso e' diferente do resto do material pre-`.8`, que foi consolidado
em `docs/archive/` no mesmo dia.

## Pacote 14: SORT: o maior ganho medido, e o que ele custa (registrado 2026-08-20)

Origem: owner 2026-08-20, ao rever a assinatura de contrato do `sort_by`. O sort e' um caso
com **tensao dura entre os vertices** (ADR-0002): ganho grande de byte, custo grande de
latencia/stream.

**O que ja' esta' MEDIDO** (lab `2026-08-17-1200`, CEP real da Receita, n=19.988):

| forma | bytes | vs baseline | ordem |
|---|---:|---:|---|
| D1 mascarado (baseline) | 164.493 | 0,0% | preserva |
| **D4a delta + sort** | **69.429** | **-57,8%** | **NAO preserva** |
| D4b idem, pagando a permutacao log2(n!) | 101.521 | -38,3% | preserva |

E' o **maior ganho de byte medido na sessao inteira**. Tambem medido (2026-08-20): o
`sort_by` **nao declara nada no wire**: o header fica byte-identico ao de um wire normal
(-> `T-FMT-CONTRACT-SIGNATURE`).

| ID | Hipotese | Status | Onde testar |
|---|---|---|---|
| H-14-01 | O sort **mata o streaming por construcao**: exige ver TODOS os valores e reordenar antes de emitir. Incompativel com o vertice latencia (ADR-0002) | **confirmada-conceitual** (e' definicional; o custo em s/MB nao foi medido) | medir junto com o P1 do `T-STUDY-USE-PROFILES` |
| H-14-02 | **Sort por BLOCO** (ordenar dentro de janelas, nao globalmente) recupera parte do ganho preservando streaming parcial | aberta | owner: *"ficaria estranho"*, medir antes de descartar; conecta com chunking/footer do `T-REL-08:113` |
| H-14-03 | **Sort ESPECULATIVO combinatorio** (testar varias ordenacoes e escolher a menor) so' faz sentido em **compressao offline** ou num **modo MAX** | aberta | e' um PERFIL DE EMISSAO (`T-STUDY-USE-PROFILES` P4), nao um default |
| H-14-04 | **Estatistica de coluna por AMOSTRA** (como os bancos fazem) permite *chutar* a distribuicao e decidir se ordenar compensa, sem varrer tudo | aberta | o `SideOutputs`/`build_schema` JA' produz features de coluna; conecta com o "prefetch orientado" do H-13-03 |
| H-14-05 | O ganho do sort depende do VOLUME: em poucos dados pode compensar mesmo com o custo; em volume o custo domina | aberta | owner: *"se forem poucos dados poderia dar vantagem"*; medir a curva |
| H-14-06 | **O `sort_by` sem funcao compressiva nao deveria existir como knob** (owner 2026-08-31): ordenar por ordenar e' fazivel ANTES ou DEPOIS do TCF, com as ferramentas que o usuario ja' tem. Fazer no meio do encode cobra o contrato de ordem (classe CONTRATO, o wire fica byte-identico ao integro) e nao devolve nada em troca. Criterio proposto: durante o encode, o sort so' se justifica se **comprimir**, ou se **habilitar algo que fora dele e' impossivel** (ver H-14-07) | **respondida 2026-09-01** ([lab](../../2026-09/2026-09-01/2026-09-01-0010-sort-by-o-que-ele-compra/)): o criterio foi APLICADO e o knob PASSA pela primeira metade. Ele COMPRIME, e muito, quando as companheiras correlacionam com a chave (-43,0% em 3 colunas todas funcao da chave; -18,4% com uma coluna independente junto). E perde muito quando nao correlacionam (+52,1% em 6 colunas independentes; o saldo vira negativo ja' na 2a coluna). Ou seja NAO e' estetico, e' dependente do dado. A cauda medida e' bem maior que os +-2-15% escritos em `docs/reference/encode-knobs.md:57`, que descrevem o miolo (corpus real: `adult` -10%, `online-retail` +2,3%). O que sobra do criterio nao e' expulsar o knob, e' tirar a adivinhacao do usuario: ver H-14-08 |
| H-14-07 | **Sort como orientacao previa para AGREGACAO EM STREAM** (owner 2026-08-31): inverte o H-14-01. O sort mata o streaming do PRODUTOR, e por isso pode habilitar o do CONSUMIDOR: com a chave agrupada, cada grupo **fecha** no instante em que a chave muda, entao o agregado parcial sai **em ordem de conclusao**, sem esperar o blob terminar. O ganho aqui nao e' byte, e' **latencia do primeiro resultado**, que e' vertice proprio no ADR-0002 | **premissa NAO se sustenta na view de hoje** (2026-09-01, [lab](../../2026-09/2026-09-01/2026-09-01-0010-sort-by-o-que-ele-compra/)): o `group_ranges` comeca com `_col(key)`, que MATERIALIZA a coluna inteira no cache. A view e' lazy por COLUNA, nao por LINHA, entao nao ha' stream para a contiguidade habilitar. Medido: `agg_by` (exige ordenado) e `group_sum` (order-free, ja' na API publica) devolvem o MESMO resultado, materializam as MESMAS colunas, decodificam as MESMAS 120 linhas, e o que exige ordenacao e' **3,6% mais lento**. A docstring do `group_sum` (view.py:952) afirma que o `agg_by` e' "mais barato": isso nao aparece na medicao e precisa de correcao. A hipotese so' volta a ser testavel com um leitor que corra por LINHA, que e' trabalho de `.9`. E quando ele existir o sort provavelmente nao e' o caminho: o `@dict` ja' carrega a pertinencia de grupo posicionalmente, e o [lab 2026-08-24-0500](../../2026-08/2026-08-24/2026-08-24-0500-lazy-oportunista/) ja' fez `group_sum` cruzando os dois streams de indices sem materializar nada e SEM ordenar, -71,8% |
| H-14-11 | **Liberar o `sort_by` no `.8R`?** (tensao achada na auditoria de docs de 2026-09-01, entre os DOIS ADRs do mesmo commit). O ADR-0049 recusa o `sort_by` em lista de registros com o argumento de que ele *"reordenaria a lista do usuario calado"*. No MESMO commit, o ADR-0050 tornou o `sort_by` nunca-pior e OPCIONAL: ele so' reordena quando isso encolhe o wire. O argumento da recusa enfraqueceu no dia em que foi escrito, porque "pode reordenar" e' bem menos agressivo que "reordena sempre" | **aberta**, sem lab | Mas NAO e' automatico, e e' por isso que vira hipotese em vez de correcao: o que muda com o FLOOR e' a FREQUENCIA do reordenamento, nao a VISIBILIDADE dele. Numa lista, a ordem continua sendo a unidade que o chamador ve', e continua nao havendo nada no wire que a assine (o header sai byte-identico, ver `T-FMT-CONTRACT-SIGNATURE`). Um reordenamento raro e' pior de depurar que um constante. O caminho honesto, se for liberar, passa por decidir a assinatura primeiro |
| H-14-09 | **A dica previa de agrupamento** (owner 2026-09-01): em vez de ordenar, o encode receberia a informacao de que o consumidor vai AGRUPAR por uma coluna, e escolheria a forma que beneficia o `decode`/`view`, sem mexer na ordem das linhas | **medida, e REDUNDANTE no caso comum** ([lab](../../2026-09/2026-09-01/2026-09-01-0130-entrega-agrupavel-ja-e-o-default/)): o FLOOR ja' entrega a forma agrupavel sozinho em **7 de 8** formas de chave (uf/status/bool/cliente/categoria/mes caem em `@dict`; so' a high-card nao, e la' o dict nem e' candidato nem ha' agrupamento a fazer). A causa e' que os dois criterios sao o MESMO: o que faz o `@dict` vencer em BYTES (poucos distintos repetindo) e' o que faz a coluna ser boa chave de grupo. A garantia vale ate' **K=100 de 200 linhas**, ou seja enquanto cada grupo tiver >=2 linhas | se um dia for feita, o pedido correto NAO e' "ordene", e' *"mantenha esta coluna em `@dict` mesmo que outro candidato seja alguns bytes menor"*: um DESEMPATE no `_best_of` (multi/core.py:560), nao uma rota nova. O ganho a cobrar dela e' MEMORIA |
| H-14-10 | **`sort_by` como FORMA CANONICA** (argumento novo, 2026-09-01): ordenar torna o wire independente da ordem em que o produtor montou as linhas, o que serve dedupe, cache por conteudo, diff e endereco por hash, e e' o que o dict cross-sessao (tier B1) precisaria pra reconhecer trafego repetido | **medida, vale so' com chave UNICA** ([lab](../../2026-09/2026-09-01/2026-09-01-0130-entrega-agrupavel-ja-e-o-default/)): 8 embaralhamentos do mesmo conjunto dao **1** wire com chave unica e **8** com empates, porque o `sorted` e' estavel e as linhas empatadas mantem a ordem de ENTRADA. E chave unica e' exatamente o caso em que agrupar nao serve pra nada | os dois argumentos do `sort_by` **se excluem**: onde o canonico vale, o de agrupamento nao. Este e' proposito OUTRO (dedupe/cache) e a forma correta dele seria ordenar por TODAS as colunas, que e' operador diferente. Conecta com o tier B1 cross-sessao |

**Achado 2026-09-01: o `sort_by` TIRA a chave da forma agrupavel** ([lab](../../2026-09/2026-09-01/2026-09-01-0130-entrega-agrupavel-ja-e-o-default/)). Ordenar agrupa os iguais, o RLE adjacente passa a vencer o `@dict` em bytes, e o `_best_of` troca de candidato (`'#TCF.8M@da=uf,v'` vira `'#TCF.8M23=uf,v'`). So' que o caminho estrutural do `group_count` (view.py:849) existe APENAS no modo `@dict`; nos demais ele cai em `Counter(self._col(col))`, que materializa as N linhas. Ou seja, no eixo que o owner propos (entrega agrupavel), o `sort_by` e' a unica operacao da API que REMOVE a coluna da forma agrupavel, e faz isso em silencio.

**Os 4 vetores ortogonais NAO apontam pro mesmo lado** (medido no mesmo lab, `uf`+contador):
- **MEMORIA**: `@dict` por construcao. O `group_count` responde materializando ZERO linhas (retem K unicos + stream cru) contra N linhas do RLE, em toda a faixa N=200/2.000/20.000. Nenhuma otimizacao apaga isso.
- **VELOCIDADE**: RLE, e a vantagem CRESCE (1,50x -> 5,39x -> 6,51x). Mas a razao e' de IMPLEMENTACAO: o caminho "estrutural" le' MENOS bytes e paga um laco Python por linha (view.py:860), enquanto o outro faz `Counter` em C sobre lista pronta. **Item de `.9`**: vetorizar esse laco inverteria o sinal, e ele e' o gargalo do L3.
- **COMPRESSAO**: dependente do dado (aqui o ordenado ganhou -26,4%, no lab 0010 perdeu +52,1% com companheiras independentes).
- **LATENCIA ao 1o resultado**: NAO medida em lugar nenhum ainda; e' o unico eixo em que o sort ainda poderia ganhar, e exige leitor por LINHA (H-14-07, `.9`).
| H-14-08 | **O FLOOR decide o sort, nao o usuario** (2026-09-01): ao passar `sort_by` o usuario JA' abriu mao da ordem das linhas, entao o encoder ja' esta' AUTORIZADO a reordenar e nada o obriga a reordenar quando isso piora. Tratar a ordenacao como mais um CANDIDATO (do jeito que o `.8M` ja' trata tcf/raw/`@`/`%`): encoda os dois, emite o menor. Vira **nunca-pior** por construcao, e o kwarg passa de "reordene por esta coluna" para "voce PODE reordenar por esta coluna se ajudar" | **SOLDADA 2026-09-01** (ADR-0050, commit da5e3de8; suite 1928 verde) ([lab](../../2026-09/2026-09-01/2026-09-01-0010-sort-by-o-que-ele-compra/)): nos 7 casos do lab evitaria **734 B de perda** e nao perderia ganho nenhum, porque o menor dos dois nunca e' pior que qualquer um deles. Custo: um encode a mais, e so' quando o `sort_by` e' pedido | exige aprovacao I5 + ADR (o `sort_by` nao tem ADR proprio, ao contrario de todos os vizinhos do ciclo de solda: 0022, 0023, 0025, 0026). Supersede a parte "combinatoria" do H-14-03 no caso de UMA chave declarada: aqui nao ha' busca, sao dois candidatos |

**Defeitos de superficie do `sort_by`, levantados na varredura de 2026-09-01** (nenhum e' hipotese, sao fatos do codigo, e cabem no `T-FMT-CONTRACT-SIGNATURE`):
- em `list[str]` o kwarg e' **ignorado calado** e isso esta' PINADO em teste (`tests/test_multi_col_rt.py:339`), enquanto as outras 4 rotas recusam com fail-loud;
- o `ValueError` de colunas de tamanhos diferentes (`encoder.py:776-780`) e' **inalcancavel**: `_tabela_flat` ja' recusa ragged antes (`encoder.py:142-144`);
- a chave de ordenacao e' `str(valor)`, entao `10` vem antes de `2`, e `None` vira a string `"None"` e colide com uma string literal `"None"` na mesma coluna;
- custo de mexer: nenhum teste pina BYTE e nenhum baseline depende dele; virar no-op quebra 7 casos (4 sao o L5 em `test_tcf_lazy.py`), remover o parametro sobe pra ~17 em 5 arquivos.

**Reafirmado 2026-08-31** (owner): a escolha da coluna e' do **CONJUNTO**, nao da coluna
isolada, ou seja "qual chave da' mais vantagem no dataset todo". Isso ja' esta' coberto por
H-14-03 (especulativo combinatorio) e H-14-04 (estatistica por amostra), e a reafirmacao
sobe a prioridade das duas: o que falta nas duas e' o **preditor**, que e' exatamente o que o
H-ORDER-FREE-01 apontou como bloqueio ("achar a melhor chave exige re-encodar muitas vezes =
custo combinatorio proibitivo; precisa heuristica/preditor, nao forca bruta").

**Nota de tensao**: o D4a nao preserva a ordem das linhas, e' lossless como CONJUNTO, nao
como sequencia. Isso o coloca na classe CONTRATO (ver `T-FMT-CONTRACT-SIGNATURE`), e a
decisao "a ordem e' semantica?" e' **do dado**, nao do formato. O D4b mede o preco de
preservar: log2(n!) = 6.779 B p/ n=5.000, e ainda sobra -38,3%.

**Triagem**: estudo, alvo `.9`/pre-1.0. Nada disto e' `.8`.

## Pacote 15: CNPJ alfanumerico (fato externo VIGENTE; registrado 2026-08-21)

Origem: IN RFB no 2.229/2024, em vigor desde jul/2026 (1a inscricao 31/07/2026), as 12
primeiras posicoes viram `[0-9A-Z]`, os 2 DV seguem numericos; DV = mod-11 c/ os MESMOS
pesos, conversao `valor = ASCII(c) - 48`. Labs: descoberta em
`2026-08-20/2026-08-20-2350-cnpj-alfanumerico/` + controle em
`2026-08-21/2026-08-21-0030-cnpj-alfa-controle/`.

**O que ja' esta' MEDIDO (controle, n=2000 real + injecao)**: o split morre em **k=1** (UM
valor novo: -38% -> raw, mesma classe do T-PENHASCO-INICIO); a nature alfanumerica e'
**plana em k** (~-36%, per-value); o posicional degrada suave (20,8 -> 29,3 KB); coluna
numerica sob spec sempre-alfa paga **+38,1%** -> coexistencia exige DOIS wire_ids. A
subclasse de lab provou que a maquina real RODA o spec via `nature=`/out-of-band sem tocar
src/tcf; o mapa do weld sao os 3 metodos com `\d` do `TemplatedCheckedSpec`.

| ID | Hipotese | Status | Onde |
|---|---|---|---|
| H-15-01 | Weld do `SPEC_CNPJ_ALFA` + generalizacao dos 3 metodos | **SOLDADO 2026-08-21** (ADR-0042; byte-neutro provado por diferencial 0/13.046) e **REFINADO no mesmo dia pelo ADR-0043**: numerico virou caso COMPACTO POR VALOR (7 chars, payload byte-identico ao legado; decode discrimina pelo comprimento), 51/51 na varredura, pior caso +1 B | ADR-0042 · ADR-0043 · labs 0030/0130 |
| H-15-02 | Chooser entre specs de CNPJ | **REMOVIDO pelo ADR-0044**: com UM spec so' nao ha' escolha a fazer. Historico do que se aprendeu: a regra ingenua "tem letra -> alfa" foi MEDIDA e reprovada (erra 8/12; virada em k/n=1/4); a soma-de-payload que a substituiu carregava residuo sistematico de ate' 3,15%; o caso compacto POR VALOR dissolveu os dois problemas | ADR-0042 §4 · ADR-0043 §3 · ADR-0044 |
| H-15-03 | **Volume futuro**: databases existentes + sintetico em volume p/ ver o regime com muitos alfanumericos (pedido do owner 2026-08-21: *"criar uma situacao em volume sintetico pra ver como seria com muitos numeros no futuro"*) | aberta, o lab 0030 e' o CONTROLE, nao o volume | Shaper + gerador estendido |
| H-15-04 | Corpus REAL alfanumerico quando existir nos dados da Receita (emissao pode ser so-consoantes. Serpro; nao confirmado na IN) -> re-medir prevalencia e o subespaco ocupado | aberta (bloqueada por dado, 1a inscricao 31/07/2026) | gate real-world |
| H-15-05 | O DV como coluna DEDUZIDA no desenho do GRUPO (split posicional + semantica de nature: raiz/ordem/DV como sub-colunas, DV a custo zero) | aberta, conecta o grupo (labs 1600-1800) com a nature | teoria do grupo |
| H-15-06 | **Case-fold como classe CONTRATO**: minuscula nao pertence ao dominio oficial (NT 2025.001 = `[0-9A-Z]`, MAIUSCULA-only); aceitar canonizando a saida perde o byte-RT -> mesma classe do sort_by/drop_names. MEDIDO: compraria **-35,6%** em coluna 100% minuscula (lab 0130 G4) | aberta, aguarda a assinatura do `T-FMT-CONTRACT-SIGNATURE` (5 perguntas com o owner) | lab 0130 §G4 · ADR-0043 §5 |

| H-15-07 | Bordas em valor de spec | **FECHADO 2026-08-21 (ADR-0045)**: vazamento do `$` corrigido (`\Z`, 0 divergencia de byte em 9.012 valores) + status `format_bordered` (bytes identicos, telemetria acionavel). O trim preguicoso foi REJEITADO (quebra o RT byte-canonico). A postura LAZY (comprimir + restaurar a borda, ~10 B/valor melhor que literal) fica como estudo `.9`, exige gramatica nova e a prevalencia real e' zero hoje | ADR-0045 · lab `0330` |
` final. Logo `'11.222.333/0001-81
'` classifica como `compressible`, o `
` e' descartado pelo filtro de simbolos, e o **RT PERDE o caractere** (`decode(encode(v)) != v`). Atinge CPF, CNPJ, IP e data-iso — NAO foi introduzido por este arco. | aberta — **NAO alcancavel pela API publica** (`tcf.encode` recusa `
` fail-loud ANTES da nature: *"valor com quebra de linha nao e' representavel"*), mas alcancavel por `tcf.natures.encode_value` direto, que e' publico. Conserto candidato: `$` -> `\Z` nas 4 regex. **Toca 4 specs = precisa de aprovacao** | verificado 2026-08-21; classe do `BUG-CHAVE-VAZIA-POSICIONAL` (o formato altera o dado) |

| H-15-08 | O LF final do wire, tem ambiguidade? tem necessidade? | **FECHADO 2026-08-21 (lab `0700`): TEM NECESSIDADE.** O par que decide e' `[]` x `['']`: `encode([])` = `#TCF.8\n` e `encode([''])` = `#TCF.8\n\n`. O LF terminador distingue **coluna vazia** de **coluna com um valor vazio**; como SEPARADOR (n-1 LFs) as duas colapsariam no mesmo corpo vazio. Ele carrega **1 bit, so' no caso de borda**, pouco, e suficiente. Pelo criterio do owner (basta nao ter ambiguidade E nao ter necessidade), NAO se qualifica pra remocao. **REVOGA** a conclusao do lab `0500` ("redundante, 55/55"), que media RECUPERABILIDADE (drop+readd ja' sabe que o LF existia) num corpus que omitia `[]`. A assimetria de emissao entre rotas segue precificada como nao-fazer (ADR-0045 §3) | lab `2026-08-21-0700-lf-a-resposta` |

| H-15-09 | **PERFIS POR CAMADA** (direcao owner 2026-08-21: *"nao quero misturar a entrada do dataset e o roundtrip pra construir, a saida em arquivo que possa ser util, e o transporte. tudo e' coisa diferente [...] um flag e um default pra cada situacao [...] so' nao pode atrapalhar o encode/decode"*). QUATRO camadas: C1 entrada · C2 roundtrip (INTOCAVEL) · C3 arquivo · C4 transporte. MEDIDO (lab `0600`): o omissivel do transporte NAO e' o LF (1 B), e' o **CABECALHO (7-8 B)**, que vale **22% a 71%** do wire em payload minusculo (multi 2x2: 21 -> 6 B). E a familia **JA' COMECOU**: `drop_names` (ADR-0029) e' exatamente uma omissao de transporte, e `T-SPEC-SEM-CARIMBO` registra a mesma ideia pro `:id`. Falta o CONCEITO que os une. PROVA de viabilidade: as transformacoes sao FUNCOES PURAS sobre o wire, inversa exata, 7/7 casos, **0 linha de encode/decode tocada**. | aberta, desenho com numeros, NAO weld. **RESSALVA CRITICA**: a tabela e' o TETO do omissivel, nao ganho liquido, o contrato fora de banda so' compensa se AMORTIZADO (WebSocket/gRPC/MQTT/envelope), nunca em HTTP avulso | lab `2026-08-21-0600-quatro-camadas` |

**Triagem**: H-15-01/02 sao candidatos `.8` (fato externo ja' vigente; decisao do owner);
H-15-03/04/05 sao estudo/`.9`.

## Estrategia de mistura

**Antes de misturar, esgotar isoladas dentro de cada pacote.**

Quando o Pacote 1 fechar (H-DA-* todas em status terminal), opcao:
- Lab de **mistura intra-pacote 1**: combinar H-DA-01 (seq-RLE) + H-DA-04 (recovery post-transicao) e medir ganho composto
- Lab de **mistura entre-pacotes**: combinar H-DA-01 + H-ED-01 (seq-RLE + escape-deduction) e medir ortogonalidade vs interferencia

Mistura e' **experimentacao tambem** (faster path que prototipo). O
prototipo clean (`experiments/lab/clean/EXP-XXX-*`) e' pra testar
**resistencia + escala** depois das misturas validadas.

## Como adicionar hipotese nova

1. Identificou hipotese durante outro experimento? **Nao misturar.**
2. Adicione entrada nesta tabela com:
   - ID unico (`H-<pacote>-<numero>`)
   - Descricao curta
   - Status (`aberta`)
   - Onde sera testada (lab/sub-exp planejado, ou "candidata a lab proprio")
3. Adicione pointer no `perguntas-abertas.md` do lab em curso, se relevante
4. Continue o experimento corrente sem ser distraido

## Atualizacao

Atualizar quando: hipotese confirmada/refutada/movida-de-status, OU
nova hipotese identificada.

**Ultima atualizacao**: 2026-08-12, ADR-0041 (spec em 3 planos) + a direcao que
explica 4 tickets de uma vez:

- **H-UM-CAMINHO-01** (single-col e' multi-col de UMA, owner 2026-08-12): "o single-col e'
  so' uma convencao humana; no codigo ele tem que ser algo perto de um multi-column que
  tem apenas uma coluna, o codigo e' o mesmo pra um ou mais". EVIDENCIA (esta rodada): as
  4 divergencias achadas tem a MESMA forma, bN no min() (single tem, `.8M` nao: 13,8%),
  split `%` (`.8M` tem, single nao: -35/-63%), `view` lazy (abre `.8M`, recusa as 11
  formas nao-M), rota plena no candidato da nature (~5,7%). UMA causa: dois caminhos de
  codigo -> cada mecanismo novo precisa de solda DUPLA e leva uma so'. Explica a
  reincidencia (5x) da classe "o candidato existe e a rota nao consulta". NAO e' unificar
  API nem formato (single-col congela no 1.0, ADR-0030), e' o caminho INTERNO. Status:
  `aberta` (**estudo depois dos TIPOS**, por sequenciamento do owner; junto com
  hierarquia, que e' um terceiro caminho). Ticket `T-UM-CAMINHO-SO`.
- **ADR-0041** (spec em TRES PLANOS): `name` legivel = codigo (nunca viaja) · `wire_id`
  curto `^[a-z][a-z0-9]{0,7}$` = dado · o CARIMBO = contrato. Medido: ` :data-iso` = 31%
  do artefato, e **o comprimento do id FLIPA o FLOOR** (em N>=11 o nome longo suprime a
  propria nature). A resolucao passa a comparar `wire_id` (senao o rename quebra o
  out-of-band). Modo SEM-CARIMBO (32 -> 15 B) = parametro NOVO, hoje quebrado nas duas
  pontas. Mapa de ids = escolha revisavel ate' o 1.0; a ESTRUTURA e' o que congela.

**Atualizacao anterior**: 2026-08-10, tres frentes revisadas e MEDIDAS (nota
`2026-08/2026-08-10-nomes-lazy-e-pulsos-revisao.md`):

- **H-NOME-SPEC-01** (grafia do nome de spec): nao ha' formalizacao, `name: str` sem
  limite/validacao; o ADR-0027 fixou ONDE a tag mora, nunca COMO se escreve. `:data-iso`
  custa **28% do artefato** (9 B de 32); `dtiso` deixaria 9,4% menor. 3 dos 4 specs ja'
  cabem em 8 chars. Contraponto: nome curto compete com AUTO-DESCRICAO (ADR-0027/0034):
  ha' piso de legibilidade. E' grafia no wire = **format change, barato so' ate' o 1.0**.
  Status: `aberta` (unico item com PRAZO). Ticket `T-NOME-SPEC-CURTO`.
- **H-LAZY-ARITM-01** (bypass aritmetico no lazy): o `view` filtra data mas MATERIALIZA
  100%. O L3 (2026-06-16) concluiu que agregar runs no modo-tcf nao era separavel, e que
  havia **0 colunas clean-numeric** no corpus. **O spec de data CRIOU a condicao**: a
  coluna vira corpo de UMA linha (`*900+1|;9617`; uteis `*900~1,3,1,1,1|`). Payload
  ordinal e' MONOTONICO -> filtro de data = intervalo aritmetico -> O(1) no tamanho do
  run. Generaliza p/ qualquer spec de alvo inteiro monotonico (contrapartida de leitura
  do "spec orienta"). Pre-requisito: filtro DECLARATIVO (hoje o predicado e' lambda
  opaca). Status: `aberta` (.9). Ticket `T-LAZY-BYPASS-ARITMETICO`.
- **H-PULSO-FASE-01** (encode em pulsos): **o wire JA' ACEITA**, RT verificado em
  1/2/4/6/12/60 pulsos; curva `32 + 15*(p-1)` bytes (cada pulso ~15 B). O bloqueio do
  V2-J (ADR-0018) e' **multi-col** (`size=` no header); o single-col flat com spec nao
  tem sizes -> o caso do owner **nao esta' bloqueado pelo formato**. Restricoes NOVAS do
  periodico: pad do 2o pulso **rotaciona por `corte mod p`**, e pulso periodico tem
  **minimo `2p+1`** valores (guard de 2 ciclos, ADR-0040), baixa latencia **nao pode
  cortar em qualquer lugar**. Status: `aberta` (.9/2.0); irma de H-ENCODE-DEADLINE-01.
  Ticket `T-PULSO-SINGLE-COL`.

**Atualizacao anterior**: 2026-08-09, familia DATA (triagem de 7 hipoteses, lab
`2026-08/2026-08-09/2026-08-09-0024-data-hipoteses-restantes/`, n=600, RT 100%):

- **H-DATA-DELTA-01** (alvo DELTA de coluna): o spec ordinal soldado (`SPEC_DATA_ISO`)
  depende do `*N+M|` (delta uniforme); regimes realistas com delta PERIODICO ou irregular
  ficam na mesa, `dias-uteis` 1590 B vs delta naive 233 B (6,8x); `espalhado-ordenado`
  3759 vs 643 (5,8x). Atrito de protocolo: nature e' per-valor, delta precisa do vizinho
  (transform de COLUNA). Status: `confirmada-empirica` (sintetico, lab
  `2026-08-09-0042-data-alvo-delta`): D1 delta-coluna ganha alfabeto-pequeno/irregular
  (345-649 B onde hoje 1085-4737; compoe com bN); PRESSUPOE `T-NATURE-CANDIDATO-BN`.
  Complementar ao H-SEQRLE-PERIOD-01, juntos sob FLOOR cobrem todos os regimes
  testados. Ticket `T-DATA-ALVO-DELTA` no STATUS.
- **H-SEQRLE-PERIOD-01** (seq-RLE periodico, ideia do OWNER anterior a esta rodada:
  "tinha pensado nisso antes mas nao tive oportunidade de testar completamente"): estender
  o seq-RLE pra delta que CICLA entre linhas (`[1,1,1,1,3]` repetindo). Hoje existe
  uniforme-entre-linhas (`*N+d|`) e per-run-dentro-da-linha (`*N+d1,d2,...|`, ADR-0016);
  o ciclico nao existe, `detect_seq_runs` quebra o run a cada mudanca de delta. Vale pra
  QUALQUER coluna numerica, nao so' data. Design: virgula ja' ocupada pelo per-run →
  sintaxe distinta; format change #TCF.8. Status: `confirmada-empirica` (sintetico,
  mesmo lab `0042`): ciclo EXATO paga UMA vez, uteis 1590→**41 B** (39x), n=6000→42
  (O(1)); ids nao-data 1959→33 (59x, nivel CORE sem nature); controles byte-identicos.
  Quebra a cada perturbacao (ruido/feriado → D1 ganha). ACHADO: forma degenerada de
  1 ciclo = LISTA de deltas, perde do D1 em tudo que importa, exigir >=2 ciclos; a
  a colocacao certa e' DENTRO do `expand_seq_marker` (preserva o teto de memoria).
  **Status: `welded` 2026-08-09 (ADR-0040, suite 1238, 39 testes novos)**, D1-D9 e
  real-world byte-identicos. Duas cacadas adversariais acharam SETE defeitos, dois deles
  criados pelos proprios consertos (o gate de canonicidade virou amplificador 16.881x; o
  FLOOR por fragmento faltava). Ticket `T-SEQRLE-PERIODICO` fechado; gerou o
  `T-FLOOR-POS-POLARIDADE` (o `min()` do HCC mede o corpo canonico, mas o que embarca e'
  `polariza(corpo)`, vale pro core de hoje).
- **H-DATA-SIBLING-01** (colunas irmas `created/updated/shipped`, delta ENTRE colunas):
  **refutada**: multi-col independente 2959 B vs delta-entre-colunas naive 2870 B =
  lacuna 3%; colunas ordenadas-ish ja' comprimem quase tao bem sozinhas. Nao paga o
  design de um mecanismo cross-column pra data. (Distinto do H-GDICT, que compartilha
  DICT, nao delta.)
- Miudos registrados no lab: sentinela e' data VALIDA (`9999-12-31` parseia → +24 B;
  `0000-00-00` nao parseia → valvula); quase-null ok ate' 99%; `YYYY-MM` recusa coluna
  inteira (spec irmao futuro, fila `T-SPEC-PARSE-X-ALVO`); spec→bN no CANDIDATO da
  nature = `T-NATURE-CANDIDATO-BN` (aguarda aprovacao).

- **H-DATA-MES-01** (alvo MENSAL, direcao do owner 2026-08-09: "olhar pelo mes, o
  incremento fica melhor"): `confirmada-empirica-SINTETICO` / **`refutada-real-world-por-
  ausencia-de-corpus`** (EXP-017 clean, 2026-08-09). Alvos per-valor com valvula: A4
  `mes*31+dia` (geral, sem convencao), A2f fim-de-mes, YM grafia `YYYY-MM`; A3 YYYYMM
  REFUTADO. SINTETICO: ganho mediano **95%** (33-48 B contra 655-2799), 7/7 casos.
  **REAL: 0,0% em 14 colunas** (TPC-H x5, br-identidades x3, football x2, receita, retail),
  e o motivo NAO e' o mecanismo: **nenhuma coluna real disponivel tem cadencia mensal**;
  o corpus e' todo diario/transacional. O regime-alvo nao esta representado. Weld fica
  CONDICIONADO a corpus com cadencia mensal (competencia/vencimento/faturamento). Este e'
  um caso novo da classe `refutada-real-world`, mas por AUSENCIA de regime, nao por
  nao-generalizacao, vale distinguir no registry. Ticket `T-DATA-ALVO-MENSAL`.
- **COROLARIO sobre os SPECS** (mesma nota): o spec nao adiciona informacao, ele escolhe
  um DOMINIO onde a aritmetica sobrevive ao dedup (ordinal/mes-epoca dao k=600 distintos,
  nada dedupa). Parte do ganho dos specs e' o nucleo compensando escolha propria. Spec e
  encaixe estrutural sao ORTOGONAIS: spec escolhe o dominio, encaixe escolhe a segmentacao.
- **H-PERF-04 / H-TH-02 (Patricia): evidencia NOVA** (mesmo lab, sonda S1): o indice do
  OBAT e' hash de TRIGRAMA (ADR-0009), e em coluna de data ISO degenera a **1 bucket com
  100% dos unicos** (`diario` e `uteis`; todo `2026-...` cai em `202`). A H-PERF-04 foi
  adiada dizendo "precisaria Patricia trie"; a medicao e' evidencia a favor de reabrir.

**Atualizacao anterior**: 2026-07-22, **H-LAZY-INPUT-01** (owner, direcao, "apenas pensar"):
o `encode` hoje exige o dataset TODO materializado (`dict[str, list[str]]`), pico de memoria =
O(dataset), e um "dicionario gigante com elementos enormes" pode ser desnecessario. Tres niveis de
laziness na ENTRADA (do mais tratavel ao 2.0): (1) **streaming por coluna**, processa 1 coluna,
emite o body, libera; o multi-col ja' itera coluna a coluna, muda o contrato de entrada pra um
iterador de colunas; pico O(1 coluna + bodies). (2) **uniques on-the-fly**: materializa so' o set
unico por coluna (o pre-pass/OBAT precisam dele; ≥1 passada), nao as linhas cruas. (3)
**iterador/gerador de entrada** (cursor de DB/arquivo, puxa sob demanda) = a visao 2.0, pilar de
streaming ADR-0018 V2-J/K (time-to-first-byte, zero-copy IO). CRITERIO DE MEDICAO (relacionado): a
performance do TCF e' medida ENTRADA(dataset)->SAIDA(wire), com o dataset PRE-MATERIALIZADO; o custo
de ler disco/json e montar o dict e' FORMALISMO, fica FORA (o harness bench_perf ja' mede `prepare`
a' parte, nao no numero de encode). Quando o TCF ganhar entrada lazy, o harness mede o caminho
streaming (pico de memoria + latencia) sem confundir com o build. Status: `aberta` (.9 nivel 1 /
2.0 nivel 3, familia ADR-0018 streaming + limite-de-memoria); confianca: Media (nivel 1 tratavel;
ganho a medir). Nao e' `.8`.

**Atualizacao anterior**: 2026-07-21, **H-JSON-CLARITY-WARN-01** (owner, QUESTAO ABERTA sem solucao):
o TCF nunca gera JSON, gera um **dataset** possivel-de-RFC-JSON; quem serializa e' uma libjson (melhor)
consumindo esse dataset. Escala N1/N2/N3 (ver `../docs/reference/json-equivalence.md` §1-bis). PROBLEMA:
"ser melhor que o json nao gera clareza sozinho", se o TCF deixa um dataset que uma libjson popular
NAO round-trip'a (ex.: `int > 2^53`, ou N2/N3), sem avisar, confunde (JSON e' popularissimo). Precisa de
um **warning/comunicacao de clareza** quando extrapola a limitacao do json-da-linguagem, talvez apontando
pra um manual nosso ou pro RFC. **MECANISMO DESCONHECIDO**: o owner explicitamente nao sabe como resolver
ainda, so' registrar. Semente ja' existe: `scripts/bench_perf/pivot.py:ijson_flags` (sinaliza `int>2^53`
como ressalva de interop, N2, sem recusar). Status: `aberta` (pos-`.8`, sem alvo); confianca: n/a (questao
de design, nao hipotese mensuravel).

**Atualizacao anterior**: 2026-07-16 (3ª do dia), **S0-S3 + revisao de fluxo**: owner registrou
H-DATASETH-COMPLETE-01, H-HIER-LINK-ALGEBRA-01, H-HIER-BOUNDARY-EMPTY-01 (programa S0-S7,
confirmada-conceitual no lab 2026-07-16-1708); a revisao de fluxo adicionou **H-HIER-EMASK-SPARSE-01**
(emask densa global, 449 B > 307 B de dados, medido), **H-HIER-FANOUT-SPLIT-01** (fan-out fixo →
colunas irmas; folhas periodicas = 96,5% do wire da telemetria sintetica) e **H-HIER-PREP-RUNS-01**
(`.9`, preparacao emite runs). Mapa hipotese→estagio S4-S7 em
[2026-07-16-2321-revisao-generosa-hierarquia.md](../2026-07/2026-07-16-2321-revisao-generosa-hierarquia.md) §4.

**Atualizacao anterior**: 2026-07-16, **7 hipoteses novas da direcao do owner (2026-07-16)**:
H-CONTRACT-EXTERN-01 (contrato externalizado + assinatura-de-contrato; REVISA materializacao-minimal:
self-containment vira default, nao invariante) · H-ACCEL-SIDECAR-01 (profiler PGO-style/dicas de
view/indice, classe droppable) · H-ENCODE-DEADLINE-01 (encode em pulsos/anytime; tensao com
byte-canonicidade → modo de perfil) · H-STRUCT-DEF-01/AMORT-01/META-01/ASDATA-01 (estrutura sem dado:
definicoes p/ formas opacas; amortizacao via contrato; meta-RLE `.9`; estrutura-como-dado). Registros:
[contrato-externalizado-e-aceleradores.md](../2026-07/contrato-externalizado-e-aceleradores.md) +
[estrutura-sem-dado-levantamento.md](../2026-07/estrutura-sem-dado-levantamento.md). Nota: as entradas 2026-07-14/15
(H-SUBST-INDEX-01, H-PROFILE-01, H-DISC-ACCEL-01, H-REPLEVEL-FLAT-VS-PORNIVEL-01) entraram no corpo sem
atualizar este rodape, reconciliado agora.

**Atualizacao anterior**: 2026-07-08, **GATE D3 do bN em 8 fontes reais: weighted 8.8% terminal / 1.7% pos-brotli → H-TYPE-02 bifurcada (terminal confirmada-empirica Media / re-comprimido refutada-real-world); nicho estreito (perde pra tcf-RLE em cadenciado)** · META-GRUPO DE TIPOS fechado (H-TYPE-00 round-trip transversal + 01/02/03 + 04 projetada + 05 perfil) + taxonomia QUANDO (entrada/processo/pos-HCC) + design de fluxo/header** ([`tipos-meta-grupo-fluxo.md`](../2026-07/tipos-meta-grupo-fluxo.md)); bN = irmao bit-packed do dict/V2-B, encaixa no min() por-coluna · H-TYPE-02/03 COM CORRECAO (baseline errado V2-B + colapso sob brotli; H-REF-05 idem) · Ciclo 1 fechado (1a tipos / 1b A-B-C / 1c fronteiras) + reframe TIPOS COMO SPECS (round-trip como regra universal de inducao) · estudo TCF-hierarquico: grupo de 8 pecas + teoria de cardinalidade (H-CARD-01..07) + nested (H-NEST-01) + T1 (H-TX-01)

- **ESTUDO TCF-HIERARQUICO (grupo de pecas, owner 2026-07-05)**: como representar documento JSON aninhado
  em TCF. NAO e' 1 lab; e' um GRUPO de 8 pecas ordenadas (dia+HHMM). Mapa:
  [`estudo-tcf-hierarquico-mapa.md`](../2026-07/estudo-tcf-hierarquico-mapa.md); guarda-chuva T-STUDY-HIERARCHICAL-TCF.
  Pecas: P1 tabelao-vs-2tabelas (RLE<->referencia, dual) · P2 tcf8-envelope · P3 linking pai/filho (blocos) ·
  P4 multi-col+N · P5 colchetes-no-meta · P6 estudo-notacoes (portador de forma) · P7 cardinalidade-inferencia
  (FD) · P8 teoria-cardinalidade (forca + rapido-vs-pleno). Teoria: [`teoria-cardinalidade.md`](../2026-07/teoria-cardinalidade.md).
  Tudo RT OK, `confirmada-conceitual` (feasibility; nao toca src/tcf; sao adaptadores/camadas externas).
  - **H-CARD-01** (rapido-vs-pleno): (a) guiada-por-estrutura (RLE do pai) e (b) plena (OBAT/HCC) coincidem
    em RT; divergem em (velocidade, razao). Avaliacao parcial: (a)=(b) com busca restrita. `em-exp`.
  - **H-CARD-02** (dominancia fraca): (b)>(a) em bytes so' com 3 condicoes (inter-item existe + guloso
    realiza + largura>overhead); MEDIDO (peca 8): em ids opacos (a) e' MENOR (+9B), encoder guloso nao-otimo.
  - **H-CARD-03** (ortogonalidade): CARDINALIDADE (multiplicidade->normalizacao/RLE) ⊥ COMPRESSIBILIDADE
    (afixo/inter-item->OBAT/HCC). MEDIDO (peca 8): coluna FRACA (mult=1) comprime muito por afixo, nao por card.
  - **H-CARD-04** (quase-cardinalidade): sob near-FD (g3>0) a via guiada exige side-channel de excecoes; a
    plena e' lossless de graca (nao afirma a FD). NAO normalizar g3>0 em silencio (lossy).
  - **H-CARD-05** (chave vs grupo): distinguir CHAVE (d=n, FD trivial, 0 repeticao, zero ganho) de
    GRUPO-COARSE (d<<n) ANTES de propor a via guiada.
  - **H-CARD-06** (order dependency): o RLE do pai exige o pai AGRUPADO. Ordem livre -> sort+RLE O(d);
    ordem semantica -> paga side-channel de permutacao (= rep/def levels do Dremel).
  - **H-CARD-07** (sobrevive ao brotli?): o ganho inter-item (camada 2) pode nao sobreviver ao brotli a
    jusante. Medir {fast,full}+brotli em real-world N>=5. `aberta`.
  - **Reconciliacao (dispositivo)**: as duas vias sao um CASCADE (arquetipo Parquet: schema-aware primeiro,
    compressor geral depois), nao rivais. Prior-art: Futamura, TANE/HyFD, g3-error, Dremel, factorized DBs.
  - **Agenda**: FD aproximada real-world · determinante composto (TANE) · two-stage medido · N:N/link posicional.

- **H-NEST-01** (JSON aninhado / "TCF aninhado similar ao JSON", owner 2026-07-05): o TCF e' tabular; o

- **H-NEST-01** (JSON aninhado / "TCF aninhado similar ao JSON", owner 2026-07-05): o TCF e' tabular; o
  nesting de DOCUMENTO (arvore obj/array) nao existe (o nesting M0 patricia-aninhado era de VALOR/afixo,
  virou HCC). Lab [`2026-07-05-nested-tcf-study/`](../../2026-07/2026-07-05/2026-07-05-nested-tcf-study/result.md).
  - **Tese medida**: JSON aninhado = esqueleto escalar (config, pequeno) + arrays-de-objetos (o volume).
    "TCF aninhado" = envelope JSON fino + 1 bloco TCF por array (design `envelope-with-tcf-blocks`, panel
    8.0/10; = "shred+reassemble" do Dremel em nivel de documento). `confirmada-conceitual`.
  - **Medido** (brotli-q11, RT 24/24): response cadenced 744pts nested-TCF **990B = 71.9% do JSON-colunar**
    (-28%); request batch n=500 **283B = 27% do raw** (array cadenciado quase-constante em N); config
    escalar <300B **perde** (169B > 140B raw); `flatten` ingenuo **explode** (path indexado). Herda o
    veredito do T1 (robusta em cadenced/batch; ausente em small/high-card). NAO muda `src/tcf`, e' gadget
    de envelope externo.
  - **Matriz de transmissao COMPLETADA** → [`../datasets/coverage-matrix.md`](../../../../../datasets/coverage-matrix.md):
    forma-tx refinada 4→7 (upload-small/upload-batch/download-bulk/download-cadenced/download-narrow-high-card/
    lazy-query/nested-response), cada celula medida. **Q1=PARCIAL, Q2=PARCIAL 2/4**. Trace OBAT/HCC por
    forma-tx em `trace_output.txt` ("experimento de sempre").

- **H-TYPE-01** (fidelidade de tipos no TCF.8H, owner 2026-07-06, Ciclo 1a): o codec hierarquico faz
  `str(v)` → JSON tipado NAO faz RT (`30`->`"30"`, `true`->`"True"`, `null`->`"None"`); so' lossless em
  all-string. Lab [`2026-07-06-2221-tcf8h-fidelidade-tipos/`](../../2026-07/2026-07-06/2026-07-06-2221-tcf8h-fidelidade-tipos/result.md).
  - **Tese (medida, RT 3/3)**: string = default (sem tag); tipo divergente = 1 letra colada no size
    (`i`/`f`/`b`/`n`), body JSON-canonico (`true`/`false`; `null`=body vazio). Custo +2B/+5B/+8B (T1/T2/T3).
    `confirmada-conceitual` (amostras minusculas; escala = 1b).
  - **Achado**: quando a folha DFS-ULTIMA e' tipada, ela perde a `ultima-folha-sem-size` (paga `:size`+tag)
    → `SAVING(L)` passa a incluir a tag; da' motivo novo ao reorder (C5): deixar folha STRING por ultimo.
  - **1b (medido, RT)**: 3 estrategias medidas, A-explicita (lossless, tag toda nao-string), B-deducao
    pura (LOSSY: `"01310"`->1310, `"true"`->bool, null->`""`), C-hibrida (tag so' na colisao). **Decisao do
    numero: C = default** (lossless + mais barato quando numeros dominam: T1/T2/T3/NUM C<=A); **A = fallback**
    (menor quando strings-ambiguas dominam: AMB C=52 > A=51). Regra crossover: custo_A=#nao-string,
    custo_C=#mal-deduzidos; C<A sse nao-strings-bem-deduzidos > strings-ambiguas. B descartada (lossy
    silencioso). Analogo direto do **hex-default** (default deduzivel + marcador so' na colisao).
  - **Formas (1b)**: aninhamento-fundo + array-vazio FECHAM RT (funcionalidade de graca); chave-ausente +
    null-em-array-misto = FRONTEIRA (tabela nao-retangular / coluna tipo-misto) -> familia do link
    posicional (Ciclo 1c). Lab [`2026-07-06-2238-tcf8h-escala-formas-e-tipos/`](../../2026-07/2026-07-06/2026-07-06-2238-tcf8h-escala-formas-e-tipos/result.md).
  - **Reframe TIPOS COMO SPECS (owner 2026-07-06)**: tipo/hex/natures = MESMO espectro de specs (minimo->rico).
    Toda spec justifica-se por COMPRESSAO ou ACELERACAO; induz-se com seguranca **sse round-trip** (regra
    universal, resolve self-description); gabarito (1a amostra) propoe, round-trip confirma. **Medido**:
    bool em TEXTO ganha so' ~6B flat (dict; HCC ja' referencia os 2 distintos), compressao por-valor (bitmap)
    e' BINARIA (V2-L); em texto o tipo vale por ACELERACAO. Numero comprime via HCC (rule_hit=None no default).
    Nota [`tipos-como-specs.md`](../2026-07/tipos-como-specs.md) + lab [`2026-07-06-2310-tipos-como-specs/`](../../2026-07/2026-07-06/2026-07-06-2310-tipos-como-specs/result.md).
    Unifica H-TYPE-01 + T-OPT-INFERENCE (hex=sub-spec numerica) + natures (ADR-0015). `confirmada-conceitual`.
  - **Revisão (owner 2026-07-15, ciclo H-SUBST-INDEX-01)**: **bool** provavelmente migra da tag C-híbrida
    para o **framework de índices de substituição** (índice reservado 1=`True`/2=`False`; resolve
    `true`-string vs `True`-bool por QUAL índice, mais limpo que a tag). **Número fica na dedução**
    (cardinalidade infinita não reserva índice). Ver [substituicao-indices-especiais-plano.md](../2026-07/substituicao-indices-especiais-plano.md).

- **H-SUBST-INDEX-01** (índices de substituição p/ especiais via dicionário pré-semeado, owner 2026-07-15):
  tratar null (e a família de especiais) na **camada de referência/dicionário do L1**: o dicionário
  por-coluna **nasce PRÉ-SEMEADO** com os reservados nos índices baixos (byte combinatório no header →
  até 8 especiais em 0..7), não como estado de máscara. NÃO é "if null desloca"; é "a tabela já começa
  preenchida" (menos lógica). Sentinelas **não-string** → sem colisão com `"null"`/`""` (corrige a
  refutação do lab `2026-07-13-1921`). **Ganho vs máscara-`0`**: unifica null-em-campo (P3a) E
  null-em-elemento (P3b) no MESMO mecanismo (a máscara precisaria de element-mask nova); estende a
  NaN/Inf (P2) e à ausência (owner D, a medir). **Custo**: toca o L1 core (numeração de refs, mesmo
  arquivo do BUG-SEQRLE) → estudo-primeiro + gate byte-canônico + aprovação. Deslocamento é DECIMAL
  (Δbytes em fronteiras 9/99/999, medir, não assumir). `aberta`, confiança: Média (design forte,
  medição pendente). Plano: [substituicao-indices-especiais-plano.md](../2026-07/substituicao-indices-especiais-plano.md).
  Candidato a SUBSTITUIR a máscara-`0` como mecanismo de P3 (a máscara de presença `.`/`-` do P1 fica).

- **H-REPLEVEL-FLAT-VS-PORNIVEL-01** (níveis "colunas com buracos" vs counts-por-nível, owner 2026-07-16,
  `.9`): na inspeção do P4a o owner aprovou o count recursivo mas registrou a preocupação: em
  profundidades maiores COM NÍVEIS EM COMUM, dá pra REUSAR partes?, "de certa forma dá pra tratar tudo
  como **colunas com buracos**", contanto que a ASSOCIAÇÃO entre níveis não se perca; o risco é "perder
  otimização semântica criando muitos marcadores só pra satisfazer o preenchimento".
  **Opinião crítica (Claude, registrada a pedido)**: (a) a preocupação é REAL mas limitada, profundidade
  D custa D colunas de count (+D emask); os counts regulares colapsam por seq-RLE, mas o custo FIXO de
  framing por coluna (size no header) é linear em D; (b) "colunas com buracos" ≈ o **def/rep-level FLAT
  do Dremel**: UM stream de números-de-nível no lugar de máscaras/counts por-nível, menos marcadores,
  PORÉM cada entrada vira um número 0..D e perde-se a separabilidade por-nível (responder "nível k" exige
  varrer o stream inteiro) → conflita com o princípio O(1)/stream/view (Ciclo 4); é EXATAMENTE um trade
  de PERFIL (API/lazy = por-nível · armazenamento/min-marcadores = flat) → candidato do [[H-PROFILE-01]];
  (c) a associação entre níveis NÃO se perde em nenhuma das duas formas (counts fixam posições; rep-levels
  fixam reinícios), o que muda é onde a informação mora; (d) reuso de níveis comuns entre CAMPOS
  (dois campos-matriz compartilhando streams de count) = território cross-column/cross-dict, também `.9`.
  Owner: "qualquer coisa revisamos no .9; fica difícil fechar todas as visões". `aberta`, confiança:
  Baixa. NÃO bloqueia o weld do P4a (a forma por-nível é a canônica do `.8`).

- **H-DATASETH-COMPLETE-01** (capacidade semântica antes do wire, owner 2026-07-16): um modelo
  recursivo fechado, objeto ordenado com nomes únicos, array ordenado e escalares JSON tipados:
  representa qualquer valor JSON padrão sem decidir header, counts, rep-level ou layout de colunas.
  Ausência ≠ `null` ≠ `"null"` ≠ `""`; número finito usa precisão decimal; duplicate keys, ciclos e
  profundidade acima do limite falham alto. **S0–S1 medido** no lab
  [`2026-07-16-1708-dataseth-s0-s3-semantica-vinculos/`](../../2026-07/2026-07-16/2026-07-16-1708-dataseth-s0-s3-semantica-vinculos/result.md):
  20/20 RT, 8/8 fail-loud, corpus canônico byte-idêntico, 20 wires `.tcf`; zero `src/tcf`.
  `confirmada-conceitual`, confiança: Média (corpus sintético de design; falta corpus realista e firmar
  política pública de identidade numérica). Ticket:
  [T-STUDY-DATASETH-COMPLETE-SEMANTICS](../../../../../tickets/T-STUDY-DATASETH-COMPLETE-SEMANTICS.md).

- **H-HIER-LINK-ALGEBRA-01** (álgebra dos portadores de vínculo, owner 2026-07-16): dado um domínio
  ordenado e explícito de pais mais payload ordenado de arestas, `counts ↔ offsets ↔ parent-index ↔
  steps` preservam o mesmo vínculo. **S2–S3 medido** no mesmo lab: 20/20 IRs reconstruíram o vetor de
  pais pelas quatro formas. `confirmada-conceitual`, confiança: Média; faltam wires físicos, custos de
  busca/decode e perfis realistas S4–S6. Ticket:
  [T-STUDY-HIERARCHY-LINK-ALGEBRA](../../../../../tickets/T-STUDY-HIERARCHY-LINK-ALGEBRA.md).

- **H-HIER-BOUNDARY-EMPTY-01** (fronteira sem skip perde pai vazio, owner 2026-07-16): somente um bit
  `first-child` não identifica quantos pais vazios foram atravessados. Contraprova construtiva:
  parent-index `[0,2,2]` e `[0,1,1]` produzem os mesmos bits `[start,start,continue]`; `step` ou bitmap
  de vazios é load-bearing. `confirmada-conceitual`, confiança: Alta para a impossibilidade no modelo;
  não decide qual portador deve ser canônico. Evidência: `outputs/23-contraprovas.txt` do lab S0–S3.

- **H-PROFILE-01** (PERFIL DE USO: parâmetro/heurística guarda-chuva, owner 2026-07-15, nome PROVISÓRIO):
  família de escolhas de representação decididas por **parâmetro OU heurística**, com **default por
  medição em MASSA depois** (não firmar agora; agora = funcionalidade). Eixo: "otimizado p/
  **API/transmissão**" (payload minúsculo, latência, terminal) × "**armazenamento/massa**" (grande,
  re-comprimido), ou heurística automática. **Consolida** sob um só guarda-chuva: (a) forma do header
  A×B (por densidade, crossover medido no lab 2026-07-15-2101); (b) null/ausência máscara×índice
  ([[H-SUBST-INDEX-01]]); (c) **bN sob perfil** (JÁ era [[H-TYPE-05]]); (d) L3 multiplicidade
  explícita×deduzida ([[H-L3-OPT-BLOCK]], em tcf-camadas-arquitetura). **Requisito estrutural**: o
  código nasce **preparado pra AMBOS** (não hard-code), pra a medição em massa comparar. `aberta`,
  confiança: Baixa (ideia registrada, sem firmar). Não construir o parâmetro agora, preparar a estrutura.
  **Nomes de perfil (2026-08-07, commit `ee807c09`)**: `stream`/`lote`/`rapido`/`memoria`/`compacto`/`auto`,
  provisórios, registrados como `T-PERFIS-MACRO` numa tabela da STATUS e nunca como arquivo. `auto` tem de
  ser o default e o comportamento de hoje, senão os baselines byte-exatos morrem; enquanto o `min()` decide
  só por byte, perfil não tem em que mandar. Superfície prevista:
  [`encode-knobs.md`](../../../../../docs/reference/encode-knobs.md).
  **Quick · em-exp, confiança A-revalidar.** Separar a escolha de representação
  (literal ou RLE por coluna) do custo do leitor e da execução compilada. Ver
  [candidato, condições e evidência local](../../../../../tickets/T-PERF-BORDAS-E-MODOS-09.md#quick).
  **Perfis sob restrições.** Escolher por carga e fronteira de Pareto, separando
  teto de recursos, esforço determinístico e prazo de relógio (H-ENCODE-DEADLINE-01).
  [Objetivos e contra-argumentos](../../../../../tickets/T-STUDY-USE-PROFILES.md#perfis)
  e [triagem pré-1.0](../../../../../tickets/T-PERF-BORDAS-E-MODOS-09.md#retorno).

- **H-HIER-SCALAR-01** (escalares especiais no DatasetH, owner 2026-07-13): `null`, `NaN`, `+Infinity` e
  `-Infinity` pertencem ao domínio de folhas da estrutura hierárquica, não ao JSON. Há três alternativas
  abertas: tag tipada explícita; domínio tipado + índices `bN`; string especial com escape reversível.
  **Restrição inegociável**: `null` ≠ ausente ≠ `"null"`; `NaN` ≠ `"NaN"`; os infinitos preservam sinal;
  a igualdade do DatasetH não pode depender de `nan == nan`. O `bN` atual é portador de domínio/índices,
  não a semântica do valor; só entra após um domínio tipado sobreviver ao RT. `aberta`, confiança: Baixa.
  **Update 2026-07-13**: o lab
  [`2026-07-13-1921-dataseth-typed-header-domain/`](../../2026-07/2026-07-13/2026-07-13-1921-dataseth-typed-header-domain/result.md)
  refutou `null=index` depois de stringificar (colisao com a string `"null"`) e exercitou duas formas
  lossless: dominio tipado inteiro no header (B direta, `k<=16`) e mapa de kinds no header + payload TCF
  string normal (B hibrida, alta cardinalidade). Evidencia sintetica, regular, sem decisao de gramatica;
  P4 ainda aberto. Plano e falsificadores: [dataseth-hierarquia-completa-plano.md](../2026-07/dataseth-hierarquia-completa-plano.md).

- **H-DISC-ACCEL-01** (discriminador como DICA de aceleração + mimemagic, owner 2026-07-14): os chars do
  discriminador (`H`/`M`/espaço/`\n`/órfão), e por extensão os marcadores por-coluna, são **DICAS** que
  permitem, TEORICAMENTE, (a) rotear pra blocos de código **compilado/acelerado por-forma** e (b) facilitar
  a **identificação do arquivo por fora** (mimemagic/libmagic). **NÃO é do TCF** e **NÃO é pra virar `if`s
  rígidos** disso, é pra o TCF ficar **modular** o bastante pra que, SE o header tiver a dica, aquela parte
  *possa* ser acelerada depois. HIPÓTESE (verificar antes de implementar; a modularidade em si já faz sentido
  e está parcialmente realizada: dispatch O(1) do ADR-0029/0031 + camadas L1/L2/L3 do ADR-0033). Otimização =
  **baixa prioridade** → NÃO implementar agora; só **preservar a separação** (não "soldar" demais as peças).
  Separação por funcionalidade > otimizar tudo agora. `aberta`, confiança: Baixa. Ver
  [tcf8-header-char-registry](../2026-07/tcf8-header-char-registry.md) + [tcf-camadas-arquitetura](../2026-07/tcf-camadas-arquitetura.md).

- **H-CONTRACT-EXTERN-01** (contrato externalizado: diretivas de header fora do wire, owner 2026-07-16):
  TCF **auto-contido por DEFAULT**; **modificadores** opt-in tiram do arquivo o compromisso de guardar as
  diretivas (header/schema/specs) e as delegam às PONTAS via **contrato padronizado** (expressável em TCF
  ou JSON), acoplado **por versão**; o wire stripped carrega só uma **assinatura-de-contrato** (3º sentido
  de "assinatura": fingerprint que IDENTIFICA o contrato, ≠ magic ADR-0001, ≠ checksum tcfx). Classe
  SEMÂNTICA: sem o contrato certo o wire stripped não decodifica → assinatura é load-bearing, verificação
  fail-loud obrigatória (mismatch nunca "tenta assim mesmo"). **Embrião JÁ no core**: `_resolve_header_spec`
  (`decoder.py:62-79`), wire carrega `:id`, spec vem por fora, aceito sse `spec.name == id`. Precedentes:
  Avro fingerprint/single-message, Confluent Schema Registry, HPACK. **REVISA** o princípio
  materialização-minimal ("nunca hint externo") → self-containment vira default, não invariante; pilar
  explicabilidade fica (default textual). Engole a forma-do-header A×B (Ciclo 3) como caso particular.
  `aberta`, confiança: Baixa (direção registrada; formato/assinatura sem design). NÃO é `.8`. Registro:
  [contrato-externalizado-e-aceleradores.md](../2026-07/contrato-externalizado-e-aceleradores.md).

- **H-ACCEL-SIDECAR-01** (arquivos de aceleração: profiler/dicas de view/índice, owner 2026-07-16):
  sidecars gerados do comportamento dos dados, **sem comprimir/descomprimir de fato**: métricas e ajustes
  que mudam o DEFAULT do encode pras condições da transmissão ("o encode não fica adivinhando"); dicas de
  intenção do view remoto (filtrar/agrupar) importáveis pelo encode/decode; índice como exemplo. Classe de
  ACELERAÇÃO: **droppable por construção**, perder o sidecar = perder só velocidade, NUNCA corretude
  (guard-rail: todo wire decodifica sem nenhum sidecar). Analogia exata: **PGO** (`.profdata`, coleta
  perfil, muda defaults da compilação seguinte). **Embriões JÁ existentes**: SideOutputs (15 campos,
  zero-custo) + `build_schema`→`to_json` + **S3 do T-FLOW-ENCODE-STRATEGIES-TELEMETRY** (telemetria
  sugestiva OFFLINE que move o custo pra 1×) + view lazy no core (H-QUERY-01) + H-QUERY-04 (índices, DESIGN)
  + H-DISC-ACCEL-01 (generalizado por esta). `aberta`, confiança: Baixa. NÃO é `.8`. Registro:
  [contrato-externalizado-e-aceleradores.md](../2026-07/contrato-externalizado-e-aceleradores.md).

- **H-ENCODE-DEADLINE-01** (desistência de encode por latência: pulsos/anytime, owner 2026-07-16):
  estourou o orçamento (~1ms) → **libera saída válida** e segue em pulsos. O owner distingue: a LINGUAGEM
  permite (qualquer encoding válido decodifica, verificado em execução: RLE não emitido → linhas
  literais; ref não descoberta → linha literal NA GRAMÁTICA do wire, com dígitos finais escapados `\`,
  a mesma forma que o encode de 1 linha isolada emite), o CÓDIGO atual não (seq-RLE exige full body:
  bloqueador já mapeado no V2-J,
  ADR-0018:167). Análogo: anytime algorithms / tiering de JIT / rate-control de vídeo. **Tensão central a
  decidir antes de qualquer weld**: saída sob deadline é válida porém **NÃO-canônica por construção** →
  conflita com gates byte-canônicos e reprodutibilidade → tem de ser MODO declarado de perfil
  ([[H-PROFILE-01]]), default segue canônico/determinístico. Interage com V2-J (mesmo bloqueador de sizes)
  e com paralelismo predefinido (T-CODE-PARALLEL-BUDGET, T-CODE-PLAN-CONTRACT). `aberta`, confiança:
  Baixa. NÃO é `.8`. Registro: [contrato-externalizado-e-aceleradores.md](../2026-07/contrato-externalizado-e-aceleradores.md).

- **H-STRUCT-DEF-01** (formas opacas → DEFINIÇÕES de wire, não compressão, owner 2026-07-16: família
  H-STRUCT-{DEF,AMORT,META,ASDATA} = "estrutura-sem-dado"; SEM relação com o pré-existente H-STRUCT-01,
  split estrutural+V2-B, welded ADR-0026): as formas
  sem dado (`[]`, `{}`, `[{}]`×N, null/escalar na raiz) são "formatos opacos... relação com a estrutura,
  não com o dado" → alfabeto FINITO de shapes → o ato certo é **definição** (tabela fechada `root_kind` +
  count explícito quando não há coluna portadora), não mecanismo de compressão, não há entropia a remover,
  há nomeação. Precisão: alfabeto é de FORMAS; contagens continuam numéricas (`[{},{}]`×1M = forma + count,
  nunca enumeração). **Interlock**: é o problema B do P4b (contagem irrepresentável, `total` vem de
  `len(1ª coluna)`) + O-FMT-20 (registro-'0' no flat) + régua do T-FMT-OMIT-OR-DECLARE (não-dedutível →
  declaração obrigatória), estudar junto, decidir junto do P4b. **Update 2026-07-17**: PARCIALMENTE `welded` via P4b, `#D<N>` ([], [{}]×N,
  contagem explícita) e `#E` ({}) SÃO as definições de raiz; resíduo aberto: dataset/objeto cujos
  campos são TODOS marcadores vazios (`{"a":{}}`), família O-FMT-20. `aberta` (resíduo), confiança:
  Média (a decomposição é medida; a forma da definição de raiz está decidida e soldada). Levantamento:
  [estrutura-sem-dado-levantamento.md](../2026-07/estrutura-sem-dado-levantamento.md).

- **H-STRUCT-AMORT-01** (estrutura repetida amortiza via contrato, 2026-07-16): num stream de N docs com o
  MESMO schema, a "compressão de estrutura" mais efetiva é **não transmiti-la N vezes**: o header sai do
  wire e vive no contrato ([[H-CONTRACT-EXTERN-01]]); wire remanescente = corpo + assinatura. Medível JÁ
  (bytes de header × N vs 1×), sem implementação: é a resposta de maior alavanca à pergunta do owner
  "estrutura é otimizada como?". `aberta`, confiança: Média (aritmética direta; depende do design do
  contrato). Levantamento: [estrutura-sem-dado-levantamento.md](../2026-07/estrutura-sem-dado-levantamento.md).

- **H-STRUCT-META-01** (o próprio meta é comprimível?, 2026-07-16, `.9`): o framing profundo repete
  literal (`m#:3[#:3[#:3[#:3[#:3[#:3[`, lab P4a `02a-framing-prof6`, +7 B/nível exato) → meta-RLE p/
  níveis uniformes é concebível. **Trade declarado**: o header É a parte human-readable do pilar
  explicabilidade, comprimir só sob perfil ([[H-PROFILE-01]]), nunca default. Medir primeiro em que
  regime o header domina o payload. `aberta`, confiança: Baixa. NÃO é `.8`.
  Levantamento: [estrutura-sem-dado-levantamento.md](../2026-07/estrutura-sem-dado-levantamento.md).

- **H-PROFILE-JSONLIKE-01** (perfil "json-like" como política de ADAPTADOR, owner 2026-07-17): owner
  propôs *"warning para comportamento similar ao json"* + *"um default com um conjunto de
  comportamentos json-like é útil"*. **Reavaliação medida** (10 bordas json × `.8H`): "json-like"
  **não é um eixo**: decompõe em (A) **capacidade** (json faz, TCF não: chave `""`, `\n` em
  valor/chave, ordem por-registro, warning seria "avisei que não sei fazer" → **implementar**);
  (B) **política de adaptador** (chave duplicada em texto, única borda onde warning é certo);
  (C) **defeito do json** (NaN/`Infinity` = **inválidos por RFC 8259**, `allow_nan=True` é o default
  do Python, e NaN quebra RT por `nan != nan`; `tuple`→`list` perde tipo; **chave não-str EMITE
  duplicata** por coerção; lone surrogate faz RT mas não é UTF-8 transmissível → copiar = importar o
  bug; TCF estrito = FEATURE); (D) **além do json** (representar em vez de tolerar → [[H-HIER-SCALAR-01]]).
  **Veredito**: das 10 bordas **exatamente 1 vira parâmetro**, e vive no ADAPTADOR (texto→DatasetH),
  fora do core, perfil `strict` (default, = contrato S0) × `json_like` (opt-in, reproduz o CPython
  json) **com cada desvio reportado**. Core segue com UM comportamento (é o que torna
  pins/gates/byte-canonicidade possíveis). `aberta`, confiança: Média. NÃO é `.8` (gadget/adaptador).
  Condições + teste: [perfil-json-like-condicoes-parametro.md](../2026-07/perfil-json-like-condicoes-parametro.md).

- **H-HIER-SIDEOUTPUTS-01** (canal de efeito colateral no `.8H`: **pré-requisito de qualquer
  warning**, 2026-07-17): **medido**: `encode_hierarchical(records) -> str`; `side_outputs`/
  `SideOutputs` **não aparecem** em `hierarchical.py` (o flat tem `encode(..., side_outputs=)`) →
  **hoje um warning no `.8H` não tem onde morar**. Precedentes: `warnings.warn(UserWarning)` em
  `multi/core.py:327` (nome vazio→anônima, a forma "aceita mas sinaliza"), mas `warnings` é global
  e dedupado por local ("once"), ruim em stream/massa; **SideOutputs** é a ponte oficial e
  `anomaly_flags`/`format_inconsistencies` **já estão previstos** (CLAUDE.md:240, zero-custo,
  "só detecta, NUNCA arruma"). Ligar SideOutputs no `.8H` destrava: warnings estruturados, profiler
  ([[H-ACCEL-SIDECAR-01]]) e schema tool sobre hierarquia. **`welded`-mínimo 2026-07-17**
  (`3c767d7`): `encode_hierarchical_so` popula `hier_info` (root_kind/n_records/n_cols/controle×dado/
  fields) + `per_col` (SideOutputs do L1 por coluna); bytes idênticos; API pública intacta.
  Warnings/política ficam pro adaptador (fora do core).
  Fonte: [perfil-json-like-condicoes-parametro.md](../2026-07/perfil-json-like-condicoes-parametro.md) §4.

- **H-HIER-EMASK-SPARSE-01** (emask densa global → por-instância/esparsa, 2026-07-16, achado da
  revisão de fluxo): `elem_null` é flag GLOBAL por campo (`hierarchical.py:241`), **um** null em
  **um** array liga emask O(total-elementos) pro dataset inteiro; e null periódico não-adjacente não
  colapsa (RLE é adjacente). **Medido**: 50 regs com `v=[1.5,None,3.5]` → emask 449 B > 307 B da
  própria coluna de dados. Candidatas: flag/emask por-instância; emask esparsa (índices dos nulls,
  o trade máscara×índice do Ciclo 4 reaparecendo em ELEMENTO, logo decisão de perfil); padrão
  periódico no L1. Onde: **S4** (wires lado a lado, T-STUDY-HIERARCHY-LINK-ALGEBRA), com o oráculo
  S1 como comparador. `aberta`, confiança: Média (sintoma medido; alternativas não).
  Fonte: [2026-07-16-2321-revisao-generosa-hierarquia.md](../2026-07/2026-07-16-2321-revisao-generosa-hierarquia.md) §2.2b.
  - **Update 2026-07-17 (suíte de controle)**: sintoma confirmado em regime realista (c06: controle
    = 29% do wire) e AMPLIADO, **counts variáveis espalhados têm o mesmo sintoma** (c07: 60%
    arrays vazios intercalados → count 201 B ≈ dados 218 B; RLE é adjacente). O portador
    esparso/por-instância candidato deve cobrir emask E counts. Pinos:
    `../tests/test_hierarchical_control_synthetics.py`.

- **H-HIER-FANOUT-SPLIT-01** (fan-out FIXO deduzido → desaninhar em k colunas irmãs, 2026-07-16):
  a "entrada inteligente" do argumento mega-tabela do owner. Array de fan-out constante k é k
  colunas disfarçadas: como array, as folhas periódicas NÃO colapsam (seq-RLE é adjacente):
  **medido**: telemetria 200×`{'t':i,'v':[1.5,2.5,3.5]}` → folhas 1804 B = **96,5% do wire**
  (counts colapsam em 8 B; TCF ainda 66% < JSON, mas o headroom é óbvio); desaninhado, seriam 3
  colunas CONSTANTES que o L1 mata em `*200|…` cada. Fan-out constante é dedutível na entrada
  (mesma família do detect_cadence); a associação não se perde (k fixo declarado no header = o
  count declarado 1×, cruza com [[H-STRUCT-ASDATA-01]] e [[H-STRUCT-AMORT-01]]). É a forma
  "tabelão/RLE" que o owner JÁ listou pro **S4**. RT deve preservar `[1.5,2.5,3.5]` como ARRAY
  (split é representação interna, não mudança de semântica). `aberta`, confiança: Média (sintoma
  e aritmética medidos; forma não desenhada).
  Fonte: [2026-07-16-2321-revisao-generosa-hierarquia.md](../2026-07/2026-07-16-2321-revisao-generosa-hierarquia.md) §2.2c.
  - **Update 2026-07-17 (par de controle c02×c03, MESMOS dados)**: com série REALISTA (random-walk)
    o split ganha **−9,5%** (3134→2836 B); o caso constante da revisão (96,5% em folhas) é o teto.
    O prêmio é função da entropia por série → decidir por medição no S4, não por regra fixa.
    Pino do SINAL (split < array) em `../tests/test_hierarchical_control_synthetics.py`.

- **H-HIER-PREP-RUNS-01** (preparação emite runs, não listas densas, 2026-07-16, **`.9`**): a
  PREPARAÇÃO do encode hierárquico materializa listas Python O(instâncias) de controle
  (counts `:355`, mask `:330/336/339`, emask `:357-363`) mesmo quando uniformes, o L1 então
  RE-detecta como run o que o emit já sabia (`len(v)` a cada append); e a derivação de schema faz
  ≥2 passadas com 4 pontos de cópia O(N) (`:202/:227/:242/:249`). Consertar = emitir runs direto
  do emit + fundir derive+emit. **Zero mudança de wire** (bytes idênticos) → é limpeza/perf pura,
  gate byte-canônico como rede. `aberta`, confiança: Baixa. NÃO fazer agora (diretriz: `.8` =
  funcionalidade). Fonte: [2026-07-16-2321-revisao-generosa-hierarquia.md](../2026-07/2026-07-16-2321-revisao-generosa-hierarquia.md) §2.2a.

- **H-STRUCT-ASDATA-01** (estrutura-como-dado: quando a shape É a informação, 2026-07-16): regime
  (árvores, malhas, matrizes; folhas triviais) onde as colunas de CONTROLE dominam os bytes. Elas JÁ
  passam pelo L1 (counts `2,1` → `*2-1|\2`; retangular colapsa `*N|`), "TCF não comprime estrutura" é
  meia-verdade: controle É comprimido, header NÃO é, formas-sem-coluna nem representáveis são. Medir se
  RLE/seq-RLE basta pros padrões de counts reais ou se counts pedem natureza própria (fan-out fixo,
  progressões), a versão estrutural da pergunta que as natures respondem pra valores. Lab proposto (3
  buckets: meta/controle/folhas). `aberta`, confiança: Baixa.
  Levantamento: [estrutura-sem-dado-levantamento.md](../2026-07/estrutura-sem-dado-levantamento.md).

- **H-TYPE-02** (bit-packing por largura `bN` p/ enum/bool baixa-cardinalidade, owner 2026-07-07): familia
  `b`/`b2`/`b4`/`b8` (k<=2/4/16/256, 1/2/4/8 bits, dominio embutido = referencia). **CORRIGIDA apos revisao
  (2026-07-07)**: medida inicialmente contra baseline ERRADO (`encode(list[str])` single-col, ignora
  `fallback`); baseline correto e' `encode({col:vals}, fallback=True)` = **V2-B** (ADR-0025, JA' weldado).
  Contra o baseline correto: razao teorica limpa `8/w` pre-brotli (8x/4x/2x, 12 colunas reais adult/tpch/
  receita). MAS gate brotli (q11) REPROVA: ganho colapsa pra 1.01x-1.33x pos-brotli (brotli ja' acha a
  entropia que V2-B deixou). Status: **GATE D3 RODADO (2026-07-08, 8 fontes reais)**:
  [`2026-07-08-1938-bn-gate-realworld-5fontes`](../../2026-07/2026-07-08/2026-07-08-1938-bn-gate-realworld-5fontes/result.md).
  Weighted nivel-tabela vs producao real (min tcf/raw/v2b/split): **8.8% pre-brotli / 1.7% pos-brotli**.
  Veredito bifurcado: **terminal (sem re-compressao) = `confirmada-empirica`** (8.8% weighted >= gate 5%,
  N=8, `confianca: Media`). CAVEATS do 8.8%: (a) tabelas grandes amostradas a **LIMIT=20000** (declarado no
  lab; weighted de tabela cheia PENDENTE, as fontes de ganho ~0-2% sao as maiores, tabela cheia deslocaria
  os pesos contra o 8.8%); (b) decomposicao F3 (2026-07-08): **so' 5.9% e' bit-packing sub-byte (w<=4)**,
  os 2.9pp restantes sao regime w=8 (k 95..256, 1 byte/idx, fora do gate k<=16 do owner), citar o 8.8%
  sempre com este asterisco (ver F3 em H-TYPE-07). **Re-comprimido = `refutada-real-world`** (1.7%,
  colapsa; F3 mostra que pode ir NET-negativo, receita -0.2%). Qualificacoes: ganho
  CONCENTRADO (0% br.pessoas high-card a 29% wine categorical-heavy); nicho ESTREITO, bN compete com tcf-RLE
  tambem, perde em low-card cadenciado/ordenado (beijing hour/month/day/year -> tcf-RLE; year=34B vs bN
  5020B); o ponto cego do ADR-0018 (hour 228.8%) JA NAO e' cego na producao atual (V2-B+cadence). WELD segue
  gated por H-TYPE-03 (owner: terminal e' representativo?) + aprovacao src/tcf + byte-canonical. Labs:
  [2026-07-06-2354-spec-bin-motor](../../2026-07/2026-07-06/2026-07-06-2354-spec-bin-motor/result.md) (secao CORRECAO),
  [2026-07-07-0028-spec-bitwidth-bN](../../2026-07/2026-07-07/2026-07-07-0028-spec-bitwidth-bN/result.md) (secao CORRECAO).
  Prior-art GENUINO anterior (achado na pesquisa pre-consolidacao): ADR-0018 ja' documentava o MESMO ponto
  cego de baixa-cardinalidade (beijing.hour, 24 unicos -> 228.8% inflacao, medido 2026-05-27, quase 6
  semanas antes); ADR-0025/V2-B ja' e' a solucao weldada; H-REF-05 (2026-06-19) ja' previa o caveat do
  brotli (qualitativo, sem numeros, agora confirmado empiricamente). Este trabalho aprofunda prior-art
  existente, nao inaugura o problema. Consolidacao completa: [tipos-como-specs.md](../2026-07/tipos-como-specs.md)
  (secao "CONSOLIDACAO E CORRECAO 2026-07-07").
  - **Prior-art ADICIONAL (achado na reorganizacao 2026-07-08)**: [`specs-capacity-map.md`](../2026-06/specs-capacity-map.md)
    ja' tinha o **"EnumSpec, veredicto: NAO construir"** (T-EXP-PACOTE5-T03): M10 (dedup+seq-RLE) VENCE
    low-card por −6.52% vs encoder enum explicito (−2.28% weighted, regressao), "o M10 ja' e' encoder
    enumerated implicito". O bN NAO overturna esse no-go: e' a variante **bit-level** que so' ganha
    **terminal** (8.8%, colapsa pos-brotli); no geral/re-comprimido o implicito vence, consistente com o no-go.
    Refina, nao contradiz.
  - **Posição no pipeline (owner 2026-07-15, ciclo H-SUBST-INDEX-01)**: bN é o **estágio 3** do pipeline
    de refinamento de especiais (descobrir → reservar índice → **bN**). O framework de índices de
    substituição deve deixar o **stream de referências empacotável por bN** (hook `.9`, sem acoplar
    agora). Ver [substituicao-indices-especiais-plano.md](../2026-07/substituicao-indices-especiais-plano.md).
- **H-TYPE-03** (TCF como representacao terminal = o escopo honesto p/ bit-packing bit-level, owner
  2026-07-07): reenquadramento proposto (NAO testado como decisao de produto): bN so' entrega ganho liquido
  quando o `.tcf` e' consumido diretamente, sem brotli/gzip/zstd depois, mesmo nicho ja' declarado pra
  V2-L (ADR-0018, "nao compete com gzip/brotli/zstd"). Falta avaliar se esse cenario e' representativo do
  uso pretendido do TCF antes de investir mais na familia bN. `aberta`, `confianca: Baixa`.
  O `T-BN-GZIP` do ADR-0036 ("medir sob gzip") e' esta pergunta e nunca virou arquivo: sob brotli, o
  H-TYPE-02 mediu o colapso do ganho; sob gzip, o estudo bN-dense do `.8M` (ROADMAP, decisoes do owner
  ainda abertas) mediu que o ganho encolhe e some com N pequeno.
- **H-TYPE-04** (bN como candidato do min() por-coluna, PROJETADA, owner 2026-07-07): bN encaixa como mais
  um candidato do `min(tcf,raw,v2b,split)` do multi-col (`multi/core.py:177-197`), reusando o mecanismo de
  marcador-de-modo por-coluna (novo char-PREFIXO ao lado de `!`/`@`/`%`, NAO sufixo `:`, que e' reservado
  ao `:id` de nature). **bN e' irmao bit-packed do dict/V2-B**: ambos = dominio+indices competindo pelas
  MESMAS colunas de baixa-card; difere so' no radix (base-94 char vs bits), por isso o brotli colapsa os
  dois juntos. `_bN_encode` recebe **dominio + stream de indices** (do ref-stream do HCC no Formato A), NAO
  `best_body`. Faltam 4 pontos (char, ramo no min(), par enc/dec) + gate "saida terminal" (opt-in, H-TYPE-03).
  `aberta/projetada`, gated por 02/03. Design completo:
  [`tipos-meta-grupo-fluxo.md`](../2026-07/tipos-meta-grupo-fluxo.md). Meta-grupo: **H-TYPE-00** (round-trip = regra
  transversal) une 01/02/03/04. **Taxonomia QUANDO** o tipo e' identificado: entrada (declarado) / processo
  (induzido no pre-pass) / pos-HCC (bN, escolha de representacao).
- **H-TYPE-05** (bN default sob guarda-chuva de PERFIL DE COMPRESSAO, owner 2026-07-07, ABERTA/ver-depois):
  em vez de bN opt-in gated, bN poderia ser DEFAULT (apos validar) com opt-OUT via um **perfil agrupado**
  (`--compress simple`/`low`/`terminal`/... bundla o tradeoff explicabilidade<->bytes, igual niveis do
  gzip/zstd/Parquet). bN "criptografa um pouco" (body de bits opaco), daí o perfil. **Tensoes**: (1) bN so'
  net-ganha TERMINAL (colapso brotli, H-TYPE-03) → o default tem de amarrar no INTENT terminal, nao ser
  blanket; o proprio `--compress` codifica isso (simple=textual, terminal/max=bN). (2) explicabilidade e'
  pilar, MAS o V2-B (dict base-94) JA' e' default e JA' e' semi-opaco → bN continua a tendencia, nao a quebra
  (grau: bN mais opaco que V2-B, bits crus vs tabela-dict-textual). Desenho a fechar depois. `aberta`,
  `confianca: Baixa`. Design: [`tipos-meta-grupo-fluxo.md`](../2026-07/tipos-meta-grupo-fluxo.md) §8.
  - **Absorvido em [[H-PROFILE-01]]** (owner 2026-07-15): o "perfil de compressão" daqui é o mesmo
    guarda-chuva do "perfil de uso" (API×armazenamento) que decide header-form, máscara×índice e L3.
- **H-TYPE-06** (heuristica de APLICACAO de spec: O(1) das features, owner 2026-07-08, ABERTA/estudo-futuro):
  decidir QUAL spec aplicar por coluna de forma barata (O(1) a partir das features que o pre-pass JA computa:
  is_numeric, cardinality, sample) SEM re-encodar pra testar cada candidato. O gate D3 deu as "escalas": bN
  vence categorico-espalhado, PERDE cadenciado/ordenado (tcf-RLE) e high-card. **Restricoes**: (1) nao
  conflitar com formas estruturadas (datas/datetime, uma coluna low-card de anos pode ser bN OU cadencia;
  ex. do owner: "so' duas categorias de anos -> bN; o resto cadenciado"); (2) **generico vs especifico**:
  tecnicas gerais (tcf/HCC/V2-B) vs specs (bN/datetime/CPF), possivelmente COLABORATIVAS (heuristica escolhe,
  ou combina). Hoje o `min()` decide por medicao (encoda todos, pega o menor), a heuristica seria um
  PREDITOR O(1) que evita o custo, ou um pre-filtro. Prior-art no repo: detect_cadence/detect_min_len
  (arvores de decisao das features) ja' fazem isso pro OBAT. Plano de estudo: fechar a lista de tipos/specs,
  medir preditor-O(1) vs min()-por-medicao. `aberta`, estudo. NAO e' bloqueador do #TCF.8.
  - **NOTA (owner percebeu 2026-07-15)**: no lab P3a, CPF/CNPJ **nao** viraram spec automatica. Estado
    CONFIRMADO: (1) natures CPF/CNPJ/IP sao WELDED mas **opt-in** (declara spec id por coluna); (2)
    **auto-deteccao NAO existe** em src/tcf (grep: sem `detect_spec`/`infer_spec`), e' exatamente ESTE
    H-TYPE-06 + T-OPT-INFERENCE, ambos ABERTOS; (3) **gap adicional do `.8H`**: o codec hierarquico
    passa strings PURAS pro `encode` por coluna, SEM config de spec → nem a nature opt-in esta' ligada no
    caminho hierarquico ainda (wiring de spec por-coluna no `.8H` = trabalho proprio, futuro). NAO e'
    do escopo do P3 (null); so' registrado pra nao se perder.
- **H-TYPE-07** (dicionario INTERNO classico + duas perspectivas do bN, owner 2026-07-08, PROPOSTA):
  bN e `@dict` sao a mesma primitiva em DOIS papeis, (a) REATIVA: pos-nucleo, `@dict`-index bit-packed
  (bN ⊂ @dict, dominio na coluna, via min()); (b) PREEMPTIVA: **dicionario interno congelado no formato**
  pra enums classicos (true/false=1bit, true/false/null=2bit "trio", yes/no, sim/nao, 0/1, Y/N), a coluna
  NAO guarda o dominio, referencia o interno (= `SPEC_REGISTRY` das natures pra enums classicos). **Honesto
  (byte NAO justifica)**: o [outer-dict/codebook](../2026-06/cep-outer-dict-codebook-pesquisa.md) ja' achou que codebook
  e' subsumido por V2-B+split (nicho payload-minusculo); dominio classico pequeno salva ~9B (menor ainda);
  + EnumSpec no-go + gate D3. **Justifica pelo eixo SPEC**: self-description (formato sabe que e' boolean →
  acesso tipado + canonicalizacao) + aceleracao + byte-minimo no nicho terminal. Feature de spec OPT-IN
  CONGELADA (pre-1.0, como SPEC_REGISTRY), NAO ganho de compressao. `aberta/proposta`, weld/freeze gated
  (owner). Detalhe: [`bn-dict-perspectivas-e-dict-interno.md`](../2026-07/bn-dict-perspectivas-e-dict-interno.md).
  - **Refinada (owner 2026-07-08): os 3 FLUXOS**: a motivacao da preemptiva = (1) dict PRE-CARREGADO
    (HCC termina, so' mapeia) + (2) rotear 3 fluxos por coluna: **F1 bypass** (aposta true/false, PULA o
    nucleo, play de LATENCIA, coberto pelo overlay de excecoes), **F2 pre-tx aceleradora** (tirar
    mascara/DV = natures ADR-0015, JA' WELDED, nada novo a construir), **F3 misto seletivo** (roda o
    nucleo, aplica bN so' em k<=16 / <=4 bits, gate mais estrito que o prototipo, casa com D3). Mapeiam
    1:1 na taxonomia QUANDO.
  - **NOMENCLATURA RESOLVIDA (owner 2026-07-08)**: `b1/b2/b4`=LARGURA FISICA (1/2/4 bits, unicas que
    tile-de-byte); `b3`=trio "b2+null" (2 bits, codigo reusado); `b5/b6/b7`=tipos especiais reservados;
    **`B` maiusculo**=bool com dict interno congelado (nao declara referencia). **Opcao B (largura exata
    b3/b5/b6/b7) MORTA**, 3/5/6/7 bits nao tile-de-byte; o code vira rotulo semantico (Opcao A refinada).
  - **F1 MEDIDO** ([lab 2026-07-08-2302](../../2026-07/2026-07-08/2026-07-08-2302-f1-bypass-latencia/result.md)): bypass
    **2.4× mais rapido que o nucleo** (2.9× vs producao), mediana de 9 colunas low-card reais, RT-OK
    (4 fontes, batch Python single-thread, numero de LATENCIA, nao gate real-world de compressao).
    Modesto mas real (o nucleo ja' dedup low-card rapido); e' LATENCIA nao byte (nicho streaming V2-J).
    Interno `B` (bool3 trio, dominio 0B congelado) RT-OK. O eixo **aceleracao** agora tem numero.
  - **Analise critica 2 (owner 2026-07-08, serializacao byte-aligned)**: so' vale binarizar com **w<=4 e
    stream byte-aligned** (w∈{1,2,4} divide 8: nenhum valor atravessa byte; padding do rabo <=7 bits =
    <=1B/coluna, decoder para em N). Isso **REFUTA a Opcao B** (larguras exatas 3/5/6/7 nao tile-iam; ganho
    b3-vs-b4 = 25% do stream de indices nao paga a complexidade no nicho terminal) → **Opcao A do owner
    volta coerente** (b/b2/b4/b8 = largura fisica; 3/5/7 = code-space livre pra papel/dict-interno).
    Registro: agrupar 8 valores → w bytes (bit-packing do Parquet) resgataria larguras exatas, anotado,
    nao recomendado. **Lifecycle F2**: specs sao GANHAS em volume de projeto (lab + gate >=15%/2-reais) e
    CONGELADAS (template CPF/ADR-0015), nunca induzidas em runtime; F1/F3=runtime genericas, F2=project-time
    semanticas. **Corrida especulativa** (filas com espera + cancel): em batch = try-classifier-first com
    early-exit (o classificador ja' e' ~o analyze_column, custa << nucleo); as filas viram reais em
    STREAMING (V2-J); aposta tardia mitigada pelo overlay-com-budget.
  - **F3 MEDIDO** ([lab 2026-07-08-2355](../../2026-07/2026-07-08/2026-07-08-2355-f3-bn-seletivo/result.md), verificado por
    workflow 4-lentes): bN-w<=4 como candidato do min() da producao, 8 fontes reais weighted. **Terminal
    5.9%** (byte-SAFE so' no terminal, por construcao min); **pos-brotli 0.5%** e NAO byte-safe, `receita`
    vai NET-NEGATIVO -0.2% (bits densos comprimem pior que base-94 repetitivo). Decomposicao: bit-packing
    sub-byte real = w<=4 (w1=1.32%, w2=1.21%, w4=3.32%); o extra ate' w=8 (2.9pp, k **95..256**) NAO e'
    bit-packing (8 bits=1 byte; vence v2b so' trocando 2 chars por 1 byte). F3 descarta. Reproduz D3
    (wide=8.8%). **Fecha os 3 fluxos**: F1=latencia (2.4x), F2=natures welded, F3=byte-neutro-a-negativo
    pos-brotli. **CONCLUSAO**: o byte NAO e' o eixo do bN, latencia/terminal e'. Nao justifica welding por
    byte; se entrar, gate = w<=4 + regime terminal, sempre como candidato do min() (nunca imposto).

- **H-TX-01** (gate de posicionamento de transmissao, pendente desde 2026-06-21): TCF+brotli vs
  **NDJSON+brotli** (o concorrente textual real, nao so' CSV). Lab
  [`2026-07-05-t1-ndjson-brotli/`](../../2026-07/2026-07-05/2026-07-05-t1-ndjson-brotli/result.md), 6 datasets reais ×
  4 scales, RT 24/24, brotli q11+q5+gzip.
  - **vs NDJSON**: `confirmada-empirica` (Alta), TCF vence 24/24, weighted 72-80% (-20-28%).
  - **vs JSON-colunar** (steelman, chaves uma vez): `refutada-parcial`, perde em 10/24 (high-card/
    poucas-colunas: pessoas, ibge, online-retail baixo); vence onde ha' estrutura (adult low-card
    largo; cadencia). NAO e' vitoria universal sobre JSON.
  - **Perfil duplo upload/download** (insight owner): download = volume; payload **cadenciado**
    (forecast: -29% vs JSON-colunar em 744 pts via RLE+delta) e' o nicho do steelman. Literatura
    atualizada em [`transmissao-api-onde-tcf-importa.md`](../2026-06/transmissao-api-onde-tcf-importa.md).
  - Nota: `brotli` nunca pinado no repo; reinstalado `brotli==1.2.0` (Google), byte-paridade com
    labs antigos confirmada. Recomendo extra `bench` no pyproject.

**Atualizacao anterior**: 2026-05-27, **H-PERF-06 REFRAMED (lcp/lcs descartado, HCC detector novo alvo)**

Workflow 5 dimensoes (profile + 3 research + prototype) revelou:
- **H-PERF-06 original (compilar lcp/lcs)**: **refutada-real-world**.
  Profile cProfile em retail 20k mostra lcp/lcs = 1.8% do encode time
  (Amdahl: 5x speedup → 1.018x overall). Prototipo Cython mediu 6.23x
  em lcp_len isolado, mas em pipeline real e' ruido.
- **HCC `_detect_compositions` e' o real bottleneck**: 88% do tempo
  (17.06s de 19.4s) em syntax.py:246-251, O(L^2) sub-tuple enumeration
  + Counter.update por iteracao.
- **H-PERF-06-v2 (proposta)**: target `_detect_compositions` em 3 fases:
  (A) algoritmica prune+early-term (~2-3x overall, risco byte-canonical);
  (B) Cython no inner loop (~1.5-2x overall, format-safe);
  (C) V2-J streaming bypassa HCC iterativo (v2.0).
- **Cython como tool**: validado (6.23x microbench em Windows MSVC),
  infraestrutura reutilizavel pra Patricia (V2-C) tambem.

Estudo completo: [docs/theory/h-perf-06-exploration.md](../../../../docs/theory/h-perf-06-exploration.md).

**Atualizacao anterior**: 2026-05-27, **Requisitos owner: streaming low-latency + disk zero-copy**

Owner registrou (2026-05-27) dois requisitos pra v2.0+ alem dos ja
listados em ADR-0018:
- **V2-J streaming online seriado** (low-latency, time-to-first-byte):
  cada etapa do pipeline libera saida o mais rapido possivel; foco
  latencia, nao throughput. Exige sub-formato pra header com sizes
  deferred (chunks ou trailer).
- **V2-K disk write + fast recovery sem buffer-over-buffer**: layout
  com offsets fixos pra column-pruning seek-based; mmap zero-copy;
  writer unico sem text.encode() copia full. Anti-pattern explicito:
  cache-over-cache / buffer-over-buffer.

Ambos registrados em [ADR-0018 V2-J/V2-K](../../../../docs/adr/0018-v2-format-roadmap.md).
Conectam com O-FMT-08 (streaming), O-FMT-14 (header desacoplavel),
T-CODE-OUTPUT-SINKS, T-CODE-ENCODER-MANAGER Fase 2+. Reabertura quando
v2.0 abrir.

**Atualizacao anterior**: 2026-05-27, **H-TH-02 Patricia estudada (workflow 4 dims)**

- **H-TH-02** (Patricia trie generalizada, registrada 2026-05-13 NUNCA testada):
  estudo de viabilidade completo em [docs/theory/patricia-trie-exploration.md](../../../../docs/theory/patricia-trie-exploration.md).
  Status: `caracterizada-adiada` (vavel mas nao urgente).
  - 4 dimensoes (teoria, contrato atual, design fit, relacao H-PERF-04) convergem:
    prototipar e' viavel SE seguir protocolo rigoroso (fork dirty lab, validar
    D1-D9 1615B exato, evitar vies dataset de H-PERF-04).
  - Hash trigrama atual (ADR-0009, 5.4x speedup) cobre v1.0; Patricia ganha
    em prefixos populares variados (URLs, factory IDs, datas multi-decada).
  - Effort 10-30h se prototipar; bloqueador principal e' byte-canonical
    (tie-break por ordem de insercao deve ser pixel-identico).
  - **Reabertura quando**: v2.0 abrir, ou se H-PERF-06 (Cython) for primeiro
    e Patricia virar foco depois. Ortogonal a Cython (multiplicariam ganho).
  - ADR-0018 V2-C atualizado com pointer pra este estudo.

**Atualizacao anterior**: 2026-05-27, **FECHAMENTO DO LIMBO + B-tier resolvido**
(lab `2026-05-27-naturezas-reais-uci/`, ADR-0018, pos-auditoria profunda):

- **Naturezas raras (#5 range, #8 arredondamento) + Pacote 7 H-LR-***:
  re-caracterizadas nos UCI (wine/beijing/online-retail). A estrutura-alvo
  EXISTE (arredondamento `.0`/`.95`, range estreito, precisao fixa), a
  refutacao anterior foi em datasets gerais (Adult/TPC-H) inadequados.
  Status: `re-aberta-caracterizada` → roadmap **v2.0** (exige format change).
- **NOVO achado: ponto cego baixa-cardinalidade**: colunas numericas curtas
  repetitivas inflam ate' 2.3x (beijing `hour` 24 unicos → 228.8% M10).
  Toggles nao corrigem (nucleo OBAT+HCC). Subsume a hipotese "enumerated"
  (Pacote 5 T03) que foi **refutada prematuramente**. → roadmap v2.0 (V2-B).
- **Fallback identity** prototipado (fork): ganho 0.8-10.2%, RT OK, mas
  exige marcador novo → v2.0 (V2-A em ADR-0018).
- **B-tier RESOLVIDO** (ablacao seq-RLE full UCI):
  - **H-DA-01** `confirmada-empirica-marginal` → **`confirmada-empirica` (A)**:
    seq-RLE economiza **29.5%** em beijing (sensores cadenced). A "1.36%
    real-world" era so' Adult/TPC-H. Revalidado em dado independente.
  - H-DA-06 (subsumida) e H-DA-10 (9.92%) confirmados, sem mudanca.
- Todos os candidatos v2.0 (fallback/dicionario/strip-sufixo/lossy)
  registrados em [ADR-0018](../../../../../docs/adr/0018-v2-format-roadmap.md).

**Atualizacao anterior**: 2026-05-22 (terceira), **PACOTE 1 WELDED canonical**
(lab `2026-05-22-pacote1-weld-canonical/`, ticket T-CODE-PACOTE1-WELD-CANONICAL,
ADR-0011):
- Novos modulos canonical: `../src/tcf/auto_cadence.py`, `obat_shape.py`,
  `composicional/hcc_seqrle.py`
- `encoder.py` agora usa pipeline delta-aware completo; `decoder.py`
  usa HCCSeqRLE.decode
- **D1-D9 baseline mudou: M9=1615B → M10=1523B (-92B, -5.70%)**
- **Real-world ganho 11.73% weighted** vs M9 puro (1,008,003B → 889,714B)
- RT 100%: 9/9 D1-D9 + 20/20 sint + 57/57 real

**Atualizacao anterior**: 2026-05-22 (segunda), H-DA-11c WELDED canonical
(refactor zero-risk; lab `2026-05-22-h-da-11c-features-unificadas/`):
- Novo `../src/tcf/column_features.py` (ColumnFeatures + analyze_column)
- Refatorado `../src/tcf/auto_min_len.py` (2 APIs: from_features + wrapper)
- `../src/tcf/encoder.py` chama `analyze_column` 1x
- **Output IDENTICO ao pre-refactor** (1615B baseline + 9.87% real-world + RT 100%)
- Prepara terreno pra T02-T07 + welding canonical futuro de detect_cadence

**Atualizacao anterior**: 2026-05-22 (primeira), H-DA-11 WELDED canonical src/tcf
(ADR-0010 + sub-exps 01-05 do lab `2026-05-21-h-da-11-auto-min-len/`):
- `../src/tcf/auto_min_len.py` (novo) + `../src/tcf/encoder.py` modificado
- **Adult+TPC-H ganho 9.87% weighted** (99,501B em 1,008,003B)
- **M9 baseline 1615B EXATO preservado** (gating n>=100)
- RT 100%: D1-D9 9/9 + real-world 57/57
- Top wins: l_comment -29,647B, fnlwgt -22,238B, l_extendedprice -20,038B

**Atualizacao anterior**: 2026-05-21, revalidacao categoria B
(lab `2026-05-21-revalidacao-categoria-B/`, ticket T-REVAL-H-DA-01-06-10):
- **H-DA-06** → `subsumida em H-DA-09b-v2` (cobertura 87.5% real-world)
- **H-DA-01** → `confirmada-empirica-marginal` (1.36% real-world vs 22.23% sint; 16.3x reducao)
- **H-DA-10** → `confirmada-empirica REAL-WORLD` (9.92% weighted!! ate -36.78% em fnlwgt; generalizou MELHOR que sintetico)
- **H-DA-11** (nova): auto-detect min_len por coluna, candidata futura
- Adicionada coluna `confianca` (Alta/Media/Baixa/A-revalidar) em hipoteses revalidadas

**Atualizacao anterior**: 2026-05-17, sub-exp 09 (H-DA-09b
confirmada-empirica, auto-detect cadence -18% vs baseline). Tambem
reescrito com:
- distincao `confirmada-empirica` vs `confirmada-conceitual`
- O-01..O-04 (observacoes empiricas separadas de hipoteses)
- ressalvas conceituais explicitas em cada confirmacao
