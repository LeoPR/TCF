# TCF 1.0 em APIs, de uma chamada à exportação

[Protocolo definido antes da coleta](../../../../scripts/bench_perf/api/PLAN.md) ·
[Agregados por entrada](evidence.json) · [Cálculo](../../../../scripts/bench_perf/api/report.py) ·
[Reprodução](#reprodução)

**Decisão para o processador 1.x.** Para um objeto, evento ou resposta montada
sob demanda, manter JSON como referência de latência. Em listas retangulares
negociáveis, incluir JSON colunar na decisão. Priorizar o leitor de literais
e tipos de `quick` e limitar o trabalho da busca em texto muito variado.
Para dados já em TCF, testar primeiro contagem e agrupamento sem reconstruir
as linhas. O resultado muda com a operação e com o estado inicial do leitor.

## O que foi testado

O protocolo extrai formas de uso dos contratos do [GitHub](https://docs.github.com/en/rest/issues/issues#list-repository-issues)
e da [Stripe](https://docs.stripe.com/api/customers/list), incluindo [eventos](https://docs.stripe.com/webhooks).
As observações de [tráfego da Cloudflare](https://blog.cloudflare.com/landscape-of-api-traffic/)
e a [pesquisa do Postman](https://voyager.postman.com/doc/postman-state-of-the-api-report-2025.pdf#page=23)
motivam GET, POST e JSON. Os corpos são simulações locais. Não há estimativa
da frequência mundial de cada rota ou distribuição de tamanhos.

- O [Shaper](../../../../scripts/bench_perf/api/samples.py) extraiu linhas completas sem reposição
  de Adult, IBGE, Wine, Beijing, Online Retail e Receita. Entre 8 e 15 campos,
  com tipos, nulos, acentos, ordem das chaves e dependências entre campos.
  TPC-H e oito controles construídos ficam separados das seis fontes observadas.
- 184 entradas, 1.398 reconstruções verificadas por execução. O [auditor](../../../../scripts/bench_perf/api/audit.py)
  relê os corpos gravados, descomprime, decodifica e confronta o JSON canônico
  com a entrada e a contraprova em disco. Os perfis têm o mesmo resultado lógico.
- Wheel universal `tcf-format==1.0.1`, assinatura `#TCF1`, Windows, CPython 3.13.13,
  zlib 1.3.1. JSON compacto UTF-8 com aceleração padrão do Python. JSON colunar
  paga transposição e reconstrução. [Quick](../../../../scripts/bench_perf/profiles.py)
  é um escritor experimental para listas retangulares com literais e RLE seletivo.
  Usa o leitor TCF comum. Objetos e estruturas aninhadas usam as APIs gerais.
- [Medição](../../../../scripts/bench_perf/api/measure.py) em processo aquecido, com ordem
  sorteada por bloco e validação fora do relógio. Cinco repetições por etapa,
  três a partir de 1.000. Total por entrada é a soma das medianas de escrita
  até bytes e de leitura desde bytes. Agregação por mediana das sementes de
  cada fonte, depois mediana entre fontes. Razões são calculadas no par
  antes de agregar. Por isso, dividir duas células agregadas pode dar outro valor.

## Teste primário

**Páginas de 30, TCF+gzip / JSON+gzip, nível 6.** Sete sorteios por fonte.
Cada fonte contribui com um sinal. Os 42 pares de páginas e as repetições
técnicas não aumentam o N inferencial.

| Fonte | Razão mediana | Redução |
|---|---:|---:|
| Adult | 0,8782 | 12,2% |
| IBGE | 0,9251 | 7,5% |
| Wine | 0,7926 | 20,7% |
| Beijing | 0,8680 | 13,2% |
| Online Retail | 0,9291 | 7,1% |
| Receita | 0,8803 | 12,0% |

Seis reduções, nenhum empate ou aumento. Mediana **0,8792**, redução **12,1%**.
Sob sinais independentes e equiprováveis, o teste exato bilateral dá
`2 / 2⁶ = 0,03125`, abaixo de 0,05. É o mínimo possível com seis sinais.
Os extremos [0,7926, 0,9291] formariam um intervalo de cobertura de 96,875%
para a mediana com fontes independentes e identicamente distribuídas e razão
contínua. A seleção por conveniência limita a interpretação ao painel.
As demais comparações são descritivas.

## Um objeto, pequenos lotes e volume

Cada célula traz **tamanho relativo ao JSON de registros na mesma condição ·
tempo total em ms**. Gzip aplicado nas duas pontas, inclusive em corpos pequenos
para testar o custo fixo. A última linha usa só Adult com três campos.

| Corpo com gzip | JSON | JSON colunar | quick | TCF padrão |
|---|---:|---:|---:|---:|
| Objeto | 1 · 0,089 | — | — | 1,103 · 1,196 |
| Evento POST | 1 · 0,096 | — | — | 1,073 · 1,361 |
| Envelope de 10 | 1 · 0,223 | — | — | 0,977 · 5,270 |
| Lista de 1 | 1 · 0,080 | 1,010 · 0,099 | 1,028 · 0,346 | 1,028 · 1,035 |
| 5 | 1 · 0,142 | 0,949 · 0,149 | 0,923 · 0,479 | 0,948 · 4,162 |
| 10 | 1 · 0,205 | 0,919 · 0,211 | 0,883 · 0,774 | 0,922 · 6,819 |
| 30 | 1 · 0,444 | 0,884 · 0,406 | 0,857 · 1,491 | 0,879 · 16,360 |
| 100 | 1 · 1,233 | 0,840 · 1,079 | 0,816 · 3,857 | 0,817 · 39,607 |
| 1.000 | 1 · 12,286 | 0,739 · 10,934 | 0,727 · 43,969 | 0,690 · 664,937 |
| 10.000 × 3 | 1 · 28,740 | 0,781 · 28,768 | 0,763 · 73,544 | 0,526 · 203,554 |

Sem gzip, em 30 linhas, o tamanho relativo cai para 0,435 no JSON colunar,
0,365 no quick e 0,325 no TCF. O gzip aproveita as chaves repetidas do JSON.
Com gzip, comparando **diretamente com JSON colunar** a cada sorteio, quick
poupa 1,3% e TCF padrão ocupa 2,6% a mais na mediana. A ordenação das
medianas individuais pode diferir da comparação pareada. O custo de CPU do
formato precisa ser justificado pela aplicação, mesmo quando se economiza texto.

### Onde se gasta tempo e memória

Sem gzip. Os tempos de parede são de 30 linhas, em ms. CPU por chamada em
blocos separados de pelo menos 250 ms. Picos em KiB de alocações rastreadas
por `tracemalloc`, em novas execuções com a entrada já carregada. CPU e
picos usam o primeiro sorteio de cada fonte. A medida exclui o RSS do processo.

| Perfil | Escrever / ler | CPU escrever / ler | Pico 30 escrever / ler | Pico 1.000 escrever / ler |
|---|---:|---:|---:|---:|
| JSON | 0,121 / 0,119 | 0,113 / 0,111 | 13,2 / 23,9 | 437 / 820 |
| JSON colunar | 0,127 / 0,109 | 0,112 / 0,095 | 8,2 / 23,0 | 253 / 754 |
| quick | 0,322 / 1,007 | 0,287 / 0,936 | 9,3 / 23,7 | 241 / 812 |
| TCF | 14,292 / 1,439 | 14,453 / 1,297 | 58,0 / 21,9 | 1.653 / 637 |

Com 1.000 linhas, quick escreve em 9,53 ms e lê em 33,66 ms. Acelerar
apenas a escrita deixa a maior parcela desse custo. A escrita do TCF padrão
nessa escala varia de 120 ms em Adult a 5.169 ms em Online Retail. A largura
e o conteúdo mudam ao passar para 10.000 × 3. Essa linha não estima a curva
para 10.000 registros completos.

**Processo novo.** Sete processos por célula com `-I -B`. Para o objeto IBGE,
importação e primeiro ciclo levaram respectivamente 46,8 e 0,059 ms com JSON,
400,1 e 26,3 ms com TCF. Em 30 linhas o primeiro ciclo levou 0,246 e 35,0 ms.
Os totais em `startup` incluem iniciar o interpretador, comunicação local e
encerramento. Uma requisição isolada em um servidor persistente já paga só
os custos do processo quente. Cache do sistema operacional permaneceu livre.

## Quanto depende da implementação

O [ensaio fatorial](../../../../scripts/bench_perf/api/factorial.py) compara a
escrita na primeira página de 30 por fonte. Após aquecimento, sete medições
por célula. O mesmo processo alterna a configuração fora do relógio e exige
identidade dos arquivos entre implementações da mesma política.

| Mediana da escrita sem gzip, ms | Caminho Python | Com aceleração |
|---|---:|---:|
| JSON | 0,793 | 0,157 |
| TCF padrão, seq-RLE ligado | 15,171 | 14,221 |
| TCF com seq-RLE desligado | 9,534 | 9,457 |

As duas primeiras linhas formam o primeiro 2×2. As duas últimas formam o
segundo. Para as interações, calcular as razões por fonte antes da mediana.

1. **Formato × aceleração.** Sem o escritor e o escape nativos do JSON e com
   o detector HCC em Python, a razão de tempos TCF/JSON foi 18,0. Ativando
   o escritor nativo do JSON e o detector Cython do TCF, foi 100,9. A
   aceleração mediana de cada um foi 5,71× para JSON e 1,07× para TCF.
   A mediana da razão de razões pareada foi 5,40. O código nativo cobre
   frações diferentes dos dois caminhos. Mesmo no caminho Python há
   operações internas em C. O ensaio mede sensibilidade a essas duas
   trocas e não permite prever o tempo de uma implementação em Rust.
2. **Seq-RLE × detector.** Com o agrupamento de sequências ligado, a razão
   de tempos ligado/desligado foi 1,33 com detector Python e 1,42 com
   Cython. A razão de razões pareada foi 0,99. Nas seis páginas o ganho
   ficou entre 0 e 3 bytes por corpo. Na sequência favorecida por construção,
   o corpo passou de 2.594 para 275 bytes. Investigar quando pular a busca,
   incluindo o custo da decisão e o risco de perder sequências úteis.
3. **Formato × gzip.** O painel de tamanhos mostra como o benefício muda
   quando a compressão de transporte já explora a redundância de nomes.
   Essa interação permanece relevante mesmo com um processador mais veloz.

### Trabalho que o relógio não explica

Os contadores usam uma passagem instrumentada separada. A saída deve ser
idêntica à gravada sem instrumentação. A extensão para 100 e 1.000 linhas é
exploratória, motivada pelo tempo de Online Retail.

| Online Retail | Chamadas OBAT / HCC | Candidatos visitados | Janelas HCC | Elementos nas janelas |
|---|---:|---:|---:|---:|
| 30 | 29 / 29 | 1.645 | 1.469 | 3.412 |
| 100 | 31 / 31 | 19.302 | 15.498 | 37.578 |
| 1.000 | 31 / 31 | 1.913.742 | 1.569.043 | 5.017.876 |

- O [OBAT](../../../../src/tcf/core/online.py) indexa prefixo e sufixo por
  trigramas. Para uma consulta que encontra K candidatos, pode visitar os
  K antes de obter o melhor afixo. O limite de comprimento permite pular
  comparações e a cobertura máxima permite parar. Nas 1.000 linhas havia
  2.471.122 posições disponíveis nas listas consultadas. A visita inclui
  candidatos descartados por comprimento, sem contar caracteres comparados.
- No [detector HCC em Python](../../../../src/tcf/composicional/syntax.py),
  a cada passagem, um bloco de r referências contíguas produz
  `r(r−1)/2` janelas de comprimento pelo menos dois. A soma dos comprimentos
  é `r(r+1)(r+2)/6 − r`, pois existem `r−k+1` janelas de comprimento k.
  A contagem cresce quadraticamente e o volume de itens copiados para as
  tuplas cresce cubicamente **nesse bloco e nessa passagem**. Os blocos e
  o número de passagens dependem da entrada. Não se deduz a complexidade
  global em linhas por esses três pontos.
- Em Adult com 1.000 linhas, observaram-se 51 visitas e quatro janelas.
  Migrar o detector isolado para outra linguagem mantém a quantidade de
  candidatos da mesma busca. A próxima comparação útil mede o trabalho
  evitado pelo filtro, o tempo de aplicá-lo e qualquer perda de compressão.

## Consultas tradicionais

[Contagem, soma, agrupamento, projeção e igualdade](../../../../scripts/bench_perf/api/queries.py)
têm cada resultado verificado contra um cálculo sobre as linhas. Nove
medições por operação e estado, no primeiro sorteio. Entradas UTF-8 sem gzip.
`Novo` inclui abrir a view ou desserializar o JSON. `Reuso` conserva a view
aquecida por essa operação ou os objetos já lidos do JSON. Cada célula traz
**JSON / TCF / quick**, em ms. A soma usa quatro fontes com grandeza numérica.

| Operação | 30, novo | 1.000, novo | 1.000, reuso |
|---|---:|---:|---:|
| COUNT | 0,121 / 0,343 / 0,220 | 3,727 / 2,676 / 1,209 | 0,0008 / 0,0126 / 0,0129 |
| GROUP BY e contagem | 0,128 / 0,326 / 0,225 | 3,821 / 2,896 / 1,989 | 0,303 / 0,094 / 0,101 |
| SUM | 0,157 / 0,405 / 0,333 | 4,758 / 4,815 / 3,990 | 0,324 / 0,252 / 0,308 |
| Duas colunas | 0,136 / 0,469 / 0,309 | 3,958 / 5,768 / 4,417 | 0,587 / 0,505 / 0,573 |
| Grupo frequente | 0,132 / 0,464 / 0,307 | 3,936 / 5,857 / 4,395 | 0,430 / 0,706 / 0,455 |
| Grupo raro | 0,129 / 0,492 / 0,296 | 3,799 / 5,681 / 4,340 | 0,209 / 0,557 / 0,148 |
| Grupo ausente | 0,121 / 0,455 / 0,293 | 3,697 / 4,954 / 4,117 | 0,159 / 0,021 / 0,101 |

`count` não materializou colunas nas páginas de 1.000. Abrir a view ainda
exige ler a estrutura. A contagem em uma lista já materializada usa `len`.
As consultas medem a biblioteca em memória. Não incluem motor SQL, índice,
rede, custo de produzir o arquivo ou desserializador incremental de JSON.
Em dados já escritos, um agrupamento pode justificar a leitura seletiva.
Para gerar TCF só para consultar uma vez, some o custo de escrita.

## Servidor, transporte e internet

[HTTP/1.1](../../../../scripts/bench_perf/api/transport.py), servidor em processo separado,
uma conexão persistente, uma requisição por vez. Uma rodada de aquecimento
e nove de medição em ordem aleatória. GET serializa no servidor e lê no cliente.
POST faz o inverso com resposta 204. Nenhum banco no trecho medido.
A coluna residual reúne HTTP, cópias, escalonamento e TCP local. Medianas
das parcelas podem não somar a mediana do total.

| GET IBGE 30, gzip | Corpo | Servidor ms | Cliente ms | Residual ms | Local ms | Modelo 40 ms, 10 Mbit/s |
|---|---:|---:|---:|---:|---:|---:|
| JSON dinâmico | 1.311 B | 0,289 | 0,157 | 0,470 | 0,920 | 41,51 ms |
| quick dinâmico | 1.164 B | 0,246 | 0,377 | 0,453 | 1,104 | 41,54 ms |
| TCF dinâmico | 1.241 B | 8,328 | 1,306 | 0,510 | 10,433 | 50,92 ms |
| JSON pronto | 1.311 B | <0,001 | 0,161 | 0,436 | 0,599 | 41,21 ms |
| quick pronto | 1.164 B | <0,001 | 0,379 | 0,431 | 0,821 | 41,31 ms |
| TCF pronto | 1.241 B | <0,001 | 1,386 | 0,449 | 1,904 | 42,38 ms |

**Internet é um modelo.** Em cada rota, somar um RTT à mediana da soma
das duas etapas da aplicação e a `0,008 × bytes / Mbit/s`, tudo em ms.
Não adicionar o residual local. O relatório calculado cruza RTT de 5, 40 e
150 ms com 1, 10 e 100 Mbit/s. Um RTT comum reduz o ganho percentual e
cancela na diferença absoluta. Cabeçalhos, janelas TCP, TLS, congestionamento,
perdas, filas e concorrência estão fora da projeção.

No GET IBGE dinâmico com gzip, quick poupa 147 bytes ao custo adicional de
0,151 ms na aplicação. O ponto de equilíbrio estimado fica em 7,79 Mbit/s.
A 1 Mbit/s economizaria cerca de 1,03 ms. A 10 Mbit/s a diferença de 0,03 ms
está sujeita ao ruído. TCF padrão poupa 70 bytes nessa página, exigindo banda
abaixo de 0,059 Mbit/s pelo mesmo cálculo. Sem gzip esse limite sobe para
3,26 Mbit/s. Esses valores dependem da máquina, da página e de quem já
possui o corpo pronto. No POST de Beijing com gzip o TCF acrescentou
21 bytes e processamento, sem cruzamento favorável neste modelo.

## O que as amostras cobrem

A [extração](../../../../scripts/bench_perf/api/samples.py) aplica os estágios de
estratificação, volume e ordem do Shaper sobre cada população carregada uma
vez. A variação total mede a distância entre distribuições de frequências.
Zero indica coincidência e um indica suportes disjuntos. O par usa duas
colunas escolhidas por tabela. Não mede todas as correlações possíveis.

| Primeiro sorteio | 1 | 30 | 100 | 100 estratificadas | 1.000 |
|---|---:|---:|---:|---:|---:|
| Distância mediana por grupo | 0,449 | 0,091 | 0,059 | 0,009 | 0,013 |
| Distância mediana por par | 0,874 | 0,276 | 0,158 | 0,074 | 0,066 |

Uma página pequena representa uma requisição possível. Pode representar mal
a população, especialmente em campos com muitos valores distintos. Em Beijing
a distância do par vento e PM2.5 ainda é 0,388 em 1.000 linhas. Em Online
Retail, com 100, a distância por país aumenta de 0,046 para 0,303 na
amostra estratificada. A [alocação do Shaper](../../../../src/shaper/strategies/stratify.py)
reserva um lugar por estrato quando possível, útil para cobertura dos países
raros. O sorteio simples continua sendo a referência de frequência.

### Controles construídos e TPC-H

Os extremos testam mecanismos, sem pretensão de limitar todos os custos.
Valores em bytes, sem gzip, com reconstrução validada.

| Caso | JSON | quick | TCF | O que isola |
|---|---:|---:|---:|---|
| Mesmo valor, 100 × 4 | 15.801 | 175 | 175 | Repetição adjacente |
| Letras aleatórias, 100 × 4 | 15.801 | 13.226 | 13.226 | Mesmo tamanho inicial com quase nenhuma repetição |
| Identificadores sequenciais, 100 × 4 | 16.201 | 13.626 | 275 | Regularidade favorável ao seq-RLE |
| Dez blocos contíguos | 2.101 | 152 | 41 | Ordem favorável |
| Mesmas linhas permutadas | 2.101 | 912 | 164 | Cardinalidade preservada |
| Nulos, escapes e Unicode | 1.169 | 445 | 143 | Integridade |
| Uma linha, cem campos | 1.493 | 1.596 | 1.596 | Custo de cabeçalho |
| Lista vazia | 2 | — | 6 | Custo fixo |
| TPC-H orders, 1.000 × 9 | 247.869 | 107.032 | 75.622 | Carga gerada, fora da inferência |

No controle aleatório, quick e TCF emitiram o mesmo tamanho, com 0,117 e
11,787 ms de escrita. A diferença justifica pesquisar uma decisão barata
antes da busca. No controle de sequência, o ganho da busca justifica
preservar um caminho capaz de detectá-la. No painel real, ordenar pelos
grupos reduziu o tamanho do quick no IBGE em 10,6% e aumentou em 16,1%
em Online Retail. O protótipo decide tentar RLE de colunas sem nulos
pelos primeiros quatro valores em lotes de pelo menos oito. Uma ordenação
só é válida se o consumidor aceitar essa ordem ou se for possível restaurá-la.

## Confiabilidade e limites

A [repetição técnica](repeat.json) em outro diretório produziu as mesmas
entradas e os mesmos 1.398 corpos, inclusive gzip. Em 30 linhas com gzip os
totais foram 0,449 ms (JSON), 0,409 (colunar), 1,571 (quick) e 16,271 (TCF).
Na primeira execução, a razão mediana entre a última e a primeira chamada
de leitura de quick, em 30 sem gzip, foi 1,126. Para TCF foi 0,988. Não
usar pequenas diferenças de tempo para declarar superioridade. A razão de
razões da aceleração foi 5,40 e 6,01 nas duas execuções. A aceleração isolada
do TCF foi 1,07× e 1,01×. Não há evidência de um ganho estável de 7%.

O desenho original tem uma combinação inaplicável. A lista vazia não tem
colunas e a API recusa `layers` nesse caso. O controle vazio permanece em
JSON × TCF e identidade × gzip, fora da variação seq-RLE. Os contadores de
volume e a repetição completa são diagnósticos adicionais. As medições
usam uma máquina, um cliente e lotes sem fila. A amostra não permite
estimar p99, capacidade simultânea ou custo de uma consulta em banco.

**Próxima validação.** Reservar fontes e sementes novas para avaliar o leitor
rápido e um filtro de busca, alternando cada mudança com a mesma implementação
sem a mudança. Exigir equivalência de leitura, limites e custos de decisão.
Em serviço, medir chegada até o primeiro byte e até o resultado em um cliente
remoto, com banco, TLS e concorrência, registrando tempos de fila e servidor.
Só então escolher perfis e limiares de uso para o processador.

## Reprodução

Para recalcular o teste, os painéis e a grade de rede dos agregados,
basta Python, da raiz do repositório. A saída vai ao terminal.

```powershell
python -m scripts.bench_perf.api.report experiments/results/format1/api/evidence.json
```

Para repetir a extração é preciso ter os sete hubs SQLite configurados
em `config/storage.json`, um compilador C e dois ambientes no mesmo CPython
3.13. O [programa](../../../../scripts/bench_perf/api/run.py) aceita os
processadores 1.0.1 e 1.0.2 e verifica a igualdade de versões nos dois
ambientes. Para reproduzir a coleta publicada, usar a wheel e a distribuição
fonte 1.0.1. O exemplo usa PowerShell e uv. Também funciona com ambientes
preparados via pip.

```powershell
uv venv --python 3.13 .venv/api-pure
uv venv --python 3.13 .venv/api-native
$pure = ".venv/api-pure/Scripts/python.exe"
$native = ".venv/api-native/Scripts/python.exe"
uv pip install --python $pure --only-binary tcf-format "tcf-format==1.0.1"
$env:TCF_REQUIRE_ACCEL = "1"
uv pip install --python $native --no-cache --no-binary tcf-format "tcf-format==1.0.1"
Remove-Item Env:TCF_REQUIRE_ACCEL
$env:PYTHONHASHSEED = "0"
$dir = "experiments/lab/dirty/$(Get-Date -Format yyyy-MM)/$(Get-Date -Format yyyy-MM-dd)"
$a = "$dir/$(Get-Date -Format yyyy-MM-dd-HHmm)-api"
& $pure -B -m scripts.bench_perf.api.run --out $a --accelerated $native
$b = "$dir/$(Get-Date -Format yyyy-MM-dd-HHmm)-api-rep"
& $pure -B -m scripts.bench_perf.api.run --out $b --accelerated $native
& $pure -B -m scripts.bench_perf.api.run --out $a --audit --repeat $b
```

Cada coleta exige pasta nova. O plano, as origens, entradas, corpos, contraprovas,
respostas de consultas e cronometrias brutas ficam locais. O modo `--audit`
reconfere uma coleta sem executar o benchmark. A opção `--repeat` confere
também a igualdade entre dois diretórios. O índice local é `outputs/INDEX.md`.
Os agregados publicados em `evidence.json` contêm a configuração, hashes dos
hubs, medições por sorteio e contagens de operações. `repeat.json` registra o
segundo painel. Nenhum deles contém linhas dos bancos ou respostas individuais.
