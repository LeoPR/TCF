# Vale preparar uma resposta TCF para vários clientes?

[Plano](../../../../scripts/bench_perf/api/REUSE.md) ·
[Medições de cache e dicionários](evidence.json) · [Quadros por coluna](frames.json) ·
[Cálculo independente](../../../../scripts/bench_perf/api/reuse_report.py) ·
[Alternativas e referências](#alternativas-e-referências)

**O caso mais defensável é uma tabela que muda pouco, recebe muitos
recortes diferentes e precisa continuar legível em texto.** O servidor
pode fazer a busca de compressão uma vez e montar novas projeções copiando
colunas. A leitura pelo cliente ainda custa caro. Quando o transporte
aceita compressão binária e o objetivo é exclusivamente latência,
JSON colunar com Zstandard é uma referência difícil de superar.

Dois mecanismos merecem decisões separadas.

| Situação | O que reutilizar | Quem precisa guardar estado |
|---|---|---|
| Resposta idêntica | Corpo pronto, se possível com validação de versão | Servidor, cliente ou intermediário |
| Novas combinações de colunas das mesmas linhas | Blocos preparados por versão e política de acesso | Só o servidor. O leitor recebe um corpo completo |
| Novas linhas do mesmo assunto | Vocabulário treinado e congelado | Emissor e receptor precisam concordar sobre a versão |
| Cliente só quer o resultado de uma consulta | Agregado ou projeção calculados na origem | Pode bastar o cache da resposta |

## Como ler o ensaio

TCF 1.0.1 com detector HCC em Cython, Windows, CPython 3.13.13,
python-zstandard 0.25.0 e libzstd 1.5.7 nível 3. O
[painel de APIs](../api/README.md) mede a wheel sem acelerador. As comparações
de tempo abaixo são internas a este ensaio. Usamos Adult, Beijing, IBGE,
Online Retail, Receita e Wine, com o Shaper. Cada fonte pesa igualmente.
Realismo aqui significa linhas observadas e fluxos plausíveis. Não temos
telemetria de requisições, frequência de atualização ou taxas de acerto reais.

São **3.402 reconstruções no ensaio principal e 126 no controle adicional**.
Entradas, corpos, dicionários e contraprovas ficam no laboratório privado.
Cada corpo é relido e confrontado com a entrada em JSON compacto UTF-8,
incluindo tipos, nulos, ordem dos campos e das linhas. As medições e o
método são públicos. A análise é descritiva. Os resultados por fonte
expõem a variação que se perderia numa média geral.

## A. Copiar colunas sem repetir OBAT e HCC

Uma aplicação oferece várias vistas de uma tabela com 1.000 registros.
A cada atualização ela prepara **todas as colunas**. Cada pedido seleciona
duas. O ensaio alterna três combinações e verifica uma nova resposta
autossuficiente. O [protótipo](../../../../scripts/bench_perf/api/reuse.py)
aceita o subconjunto plano de registros nomeados dessas amostras.
Ele recupera o modo, o tamanho em bytes e o tipo de cada coluna e emite
um cabeçalho `#TCF1R` com os corpos na ordem solicitada. O leitor comum
reconstrói o resultado. É uma experiência com detalhes internos do formato,
sem API nova ou alteração de `src/tcf/`.

A tabela mostra ms por etapa sem Zstandard. O custo inicial inclui gerar
os fragmentos. A rota direta seleciona os campos das linhas e serializa
o resultado a cada pedido. O cache só monta o novo corpo. O cliente volta
a materializar as linhas. Cada fonte usa a média dos três pares de colunas
após a mediana de cinco tempos por par. A tabela resume as seis fontes
por mediana. O espaço conta o conteúdo, excluindo os objetos do runtime.

| Representação | Preparar uma vez | Servidor direto | Montar do cache | Ler no cliente | Cache de colunas |
|---|---:|---:|---:|---:|---:|
| JSON registros | — | 1,315 | — | 0,604 | — |
| JSON colunar | 3,37 | 1,320 | 0,016 | 0,877 | 84.400 B |
| Quick | 10,49 | 1,832 | 0,013 | 3,414 | 71.104 B |
| TCF padrão | 407,15 | 33,322 | 0,011 | 4,057 | 30.767 B |

**Quando preparar compensa para o servidor?** Dentro de cada formato, o
primeiro número de pedidos com saldo de processamento positivo é a parte
inteira de `preparo / (escrita direta − montagem)` mais um, se houver
economia por pedido. Vale para o mix de projeções medido entre duas
atualizações. Isso não determina qual formato vence na ponta do cliente.

| Sem compressão externa | Receita | Beijing | Adult | IBGE | Wine | Online Retail |
|---|---:|---:|---:|---:|---:|---:|
| JSON colunar | 2 | 3 | 4 | 2 | 5 | 3 |
| Quick | 4 | 3 | 6 | 2 | 7 | 10 |
| TCF padrão | 3 | 6 | 9 | 12 | 23 | 82 |

Um serviço que já guarda o arquivo TCF pode reaproveitar a escrita que fez
para persistir. O cálculo acima cobra o preparo integral de um cache novo.
Uma página personalizada, alteração de ordem ou filtro por usuário pode
invalidar os fragmentos. Se só houver três respostas fixas, pré-calcular
as três é um controle obrigatório. As três combinações aqui representam
pedidos de projeção, sem estimar a diversidade em produção.

### Somar processamento e transporte

Custo por pedido em ms, com R pedidos para uma versão da tabela:

`preparo/R + escrita + leitura + 0,008 × bytes / banda em Mbit/s`

O modelo usa banda útil e retira o RTT idêntico dos dois lados. Não
representa latência total de internet. Não inclui TLS, banco, fila, cache
miss remoto ou concorrência. Em cada fonte comparamos o menor custo entre
TCF direto e preparado com o menor entre JSON de registros, colunar direto
e colunar preparado. É uma escolha retrospectiva favorável a ambos.
O controle de corpo pronto exclui preparo e escrita na requisição.

| Pedidos por versão | Transporte | Mbit/s | Razão de tempo TCF / JSON | Fontes com TCF mais rápido |
|---|---|---:|---:|---:|
| 100 | Texto direto | 1 | 0,50 | 6/6 |
| 100 | Texto direto | 10 | 1,15 | 3/6 |
| 1.000 | Texto direto | 10 | 0,71 | 5/6 |
| 1.000 | Texto direto | 100 | 2,61 | 0/6 |
| 1.000 | Zstandard por resposta | 1 | 1,00 | 3/6 |
| 1.000 | Zstandard por resposta | 10 | 2,07 | 0/6 |
| Corpo pronto | Zstandard por resposta | 10 | 1,74 | 0/6 |

Um requisito de texto direto muda a decisão. Se JSON puder usar Zstandard,
a economia em relação ao JSON textual deixa de ser argumento suficiente.
Também é importante comparar com o **resultado**. Para calcular um agrupamento
no cliente sobre a tabela inteira, o JSON colunar sem Zstandard levou 1,48 ms,
o TCF 2,89 ms e o JSON de registros 3,98 ms. Se o cliente precisa só do
agrupamento, receber a resposta pronta exigiu 0,015 ms de leitura e
48,5 B de corpo na mediana. O custo de produzi-la na origem fica fora
desse controle.

## Controle adicional. Copiar até a compressão de transporte

O [RFC 8878, `3.1](https://www.rfc-editor.org/rfc/rfc8878.html#section-3.1)
permite concatenar quadros independentes. O
[controle exploratório](../../../../scripts/bench_perf/api/reuse_frames.py)
compara comprimir a projeção a cada pedido com guardar um quadro por coluna.
Em JSON colunar a pontuação também vira quadros reutilizáveis. Em TCF o
servidor comprime o novo cabeçalho e copia os quadros dos corpos. Todos os
caminhos leem o fluxo completo com o mesmo leitor. Cada projeção reconstruída
precisa ser idêntica também **antes** da desserialização. Quinze rodadas por par.

| Perfil | Comprimir ao montar | Copiar quadros | Leitura com quadros | Conteúdo do cache | Corpo enviado |
|---|---:|---:|---:|---:|---:|
| JSON colunar | 0,178 ms | 0,008 ms | 0,983 ms | 19.881 B | 3.262 B |
| Quick | 0,163 ms | 0,017 ms | 3,218 ms | 19.239 B | 3.169 B |
| TCF | 0,136 ms | 0,016 ms | 3,313 ms | 17.592 B | 2.956 B |

Com os quadros prontos, o TCF teve **14,7% menos bytes transmitidos** na
mediana pareada contra JSON colunar, com redução nas seis fontes. O conteúdo
retido caiu 12,7%. As razões são calculadas por fonte antes da mediana.
A 10 Mbit/s o tempo modelado de montagem, transferência e leitura foi
**1,55×** o do JSON colunar, com perda nas seis fontes. A 1 Mbit/s a razão
ficou em 0,995, perto demais de um empate para orientar produção.
Este controle assume cache quente. Criar os quadros acrescentou 0,42 ms
ao preparo do TCF e 0,69 ms ao do JSON colunar. O protótipo de medição
retém as variantes para comparar. A coluna de espaço representa só os
conteúdos necessários para servir a variante indicada. Verificar o suporte
do leitor a múltiplos quadros antes de considerar HTTP ou SDKs de terceiros.

## B. Reutilizar vocabulário entre conexões

Um sorteio diferente por fonte traz 1.920 linhas. Para cada representação,
64 páginas de 20 registros treinam um dicionário Zstandard de 4.096 B.
As 32 páginas seguintes, disjuntas por posição, são codificadas com e sem
ele. O treino termina antes da avaliação. Valores podem naturalmente se
repetir. O teste reabre a tabela gravada e verifica que a descompressão
com contexto ausente falha. Todos os corpos são codificados de forma
independente. Os clientes são simulados por contabilidade de tráfego.

**Economia em relação ao mesmo formato com Zstandard sem dicionário.**
O sinal negativo indica tráfego adicional. São sempre 32 mensagens no total.

| Representação | Dicionário residente | 1 cliente novo | 4 novos, 8 páginas cada | 1 novo e 64 B extras por página |
|---|---:|---:|---:|---:|
| JSON registros | 27,0% | 12,0% | −29,6% | 5,0% |
| JSON colunar | 29,7% | 13,9% | −30,5% | 6,1% |
| Quick | 29,6% | 14,1% | −34,2% | 6,2% |
| TCF padrão | 29,4% | 15,3% | −30,3% | 7,4% |

A conta subtrai um dicionário integral por cliente novo e versão, além da
sobrecarga hipotética quando indicada. O identificador nativo já está no
quadro. O modelo de 64 B testa sensibilidade. Não é o formato HTTP `dcz`.
Em TCF, a primeira página com economia acumulada projetada pela média ficou
entre **11 e 25 páginas por cliente e versão**, ou entre 13 e 40 sob a
hipótese dos 64 B. Quando cada página vai para um cliente novo, nenhum
dos quatro formatos paga o envio do dicionário nessas fontes.

**A vantagem é do contexto compartilhado.** Comparando os totais pareados
de TCF e JSON colunar, ambos com dicionário e um cliente novo, TCF custou
1,1% a mais na mediana. A escrita do TCF ficou em 10,06 ms sem dicionário
e 9,99 ms com ele, em três rodadas por mensagem. Esse ensaio não demonstra
redução da busca OBAT. O treino do dicionário de TCF levou 31,12 ms na
mediana, fora a produção das páginas de treino. Um serviço também precisa
orçar retenção, treinamento, atualização, falhas e negociação.

O benefício para muitos clientes pode vir da preparação única no servidor.
A economia de banda depende de quantos pedidos **cada destinatário** consegue
fazer antes de perder aquele contexto. O sorteio pressupõe distribuição
estável. Uma mudança de vocabulário exige avaliação temporal separada.

## Alternativas e referências

Esta é uma comparação de mecanismos pelos documentos dos projetos. Os
tempos acima incluem apenas os formatos do ensaio. Os projetos a seguir
não foram cronometrados aqui.

| Necessidade | Referência e implicação para o TCF |
|---|---|
| Contrato textual simples | [JSONColumns do ClickHouse](https://clickhouse.com/docs/reference/formats/JSON/JSONColumns) representa cada campo por um array em um objeto JSON. É um controle aplicável em sistemas que já leem JSON. [Tabular-JSON](https://tabular-json.org/) oferece tabelas em linhas com dados aninhados. Se o custo dominante for repetir cabeçalhos, medir essas soluções primeiro. |
| Contexto textual de modelos | [TOON, especificação em elaboração](https://github.com/toon-format/spec) declara os nomes uma vez para matrizes uniformes. Avaliar no projeto auxiliar com tokens do modelo, respostas corretas e falhas de interpretação. Redução em bytes não garante redução em tokens. |
| Dicionário estático e acesso individual | [FSST](https://github.com/cwida/fsst) permite recuperar strings individualmente. [FSST+](https://github.com/cwida/fsst_plus) compartilha prefixos em blocos e explora ordenar as entradas do dicionário. Vale comparar com OBAT em nomes, produtos e caminhos preservando a ordem dos registros. |
| Melhor escolha de símbolos | [OptFSST, ADMS 2026](https://vldb.org/2026/Workshops/VLDB-Workshops-2026/ADMS/ADMS26_4.pdf) usa programação dinâmica para encontrar a melhor codificação dada uma tabela fixa. O algoritmo distingue o custo de descobrir símbolos do custo de aplicá-los. A prova de otimalidade é específica da função de custo do artigo. |
| Consulta sobre dados comprimidos | [Vortex](https://docs.vortex.dev/concepts/scanning) leva projeções e filtros à origem, elimina zonas por estatísticas e adapta a ordem dos filtros. [Lance 2.3](https://www.lancedb.com/blog/lance-2-3) trata leitura aleatória e sequencial sobre a mesma representação em armazenamento de objetos. Se inspeção textual é dispensável, comparar diretamente com leitores nativos antes de escolher um formato analítico. |
| Eventos e logs semiestruturados | [CLP para JSON](https://docs.yscope.com/clp/v0.9.0/user-docs/core-clp-s) e o [CLP+ experimental](https://docs.yscope.com/clp/main/user-docs/core-clpp/index.html) tratam busca e extração de campos em logs. Logs com estrutura variável exigem um ensaio próprio. |
| Dicionários por lotes | [Arrow IPC](https://arrow.apache.org/docs/format/Columnar.html#ipc-streaming-format) intercala lotes de dicionário e dados e admite extensões por delta. O consumidor precisa conhecer a definição antes de usar a chave. É uma referência para entrega fora de ordem, reinício e recuperação. |
| Vocabulário no transporte | [Zstandard](https://github.com/meta/zstd/blob/dev/lib/zdict.h) permite treinar um dicionário com exemplos. O [Google Search](https://developer.chrome.com/blog/search-compression-dictionaries) documenta Brotli com dicionário separado e renovado por amostras. Em abril de 2026 a [Cloudflare anunciou a beta de repasse](https://developers.cloudflare.com/changelog/post/2026-04-30-shared-dictionaries-passthrough-beta/), deixando a gestão na origem. |

### O experimento que falta para a versão 2.0

O desenho proposto para B1 considera um **dicionário por contrato e domínio
de autorização**, reutilizável entre conexões. Um trabalhador pode treinar
com exemplos autorizados e publicar uma geração imutável. O pedido usa a
geração conhecida pelas duas pontas ou recebe uma resposta autossuficiente.
Se houver dependência externa obrigatória para interpretar o corpo, aplicar
a [decisão de formato](../../../../docs/adr/0053-assinatura-publica.md).

1. Separar os estados do produtor e do consumidor. Começar com um vocabulário
   que apenas orienta a busca do produtor, emitindo os símbolos necessários
   dentro do arquivo. Comparar essa opção com símbolos externos versionados.
2. Treinar em um intervalo e testar no seguinte. Variar clientes frios, tempo
   entre atualizações, troca de assunto, mensagens fora de ordem e perda do
   dicionário. Registrar tentativas de busca, cópias, CPU, memória, tempo até
   o primeiro dado, bytes de anúncio e tráfego de reposição. Preservar um
   controle com cache de resposta completa.
3. Para um protocolo de transporte, seguir o [RFC 9842](https://www.rfc-editor.org/rfc/rfc9842.html)
   e suas [considerações de segurança](https://www.rfc-editor.org/rfc/rfc9842.html#section-9).
   Separar origens e permissões, validar o conteúdo por hash, particionar
   caches e impedir mistura de segredos com entradas controladas por
   terceiros. Um dicionário treinado pode carregar fragmentos do corpus.
   Não distribuir os gerados neste ensaio. Conferir limites do leitor,
   expiração, revogação e retorno à resposta completa antes de servir tráfego.

## Reprodução

Os agregados e as comparações são recalculáveis com a biblioteca padrão,
sem bancos, a partir da raiz do checkout.

```powershell
$dados = "experiments/results/format1/reuse"
python -m scripts.bench_perf.api.reuse_report "$dados/evidence.json" "$dados/frames.json"
```

Para repetir as medições, usar os sete hubs do [painel original](../api/README.md#reprodução)
na coleta desse painel e os seis observados nas novas coletas. O painel
precisa ficar disponível localmente. Usar o ambiente acelerado daquele
procedimento, com o mesmo Python 3.13 e o processador 1.0.1. A variável
`$a` aponta para a coleta local do painel e `$native` para o seu Python
com Cython. Os comandos pressupõem a raiz do repositório.

```powershell
uv pip install --python $native "zstandard==0.25.0"
$env:PYTHONHASHSEED = "0"
$dia = Get-Date -Format yyyy-MM-dd
$base = "experiments/lab/dirty/$(Get-Date -Format yyyy-MM)/$dia"
$estudo = "$base/$dia-$(Get-Date -Format HHmm)-contexto"
& $native -B -m scripts.bench_perf.api.reuse --panel $a --out $estudo
$quadros = "$base/$dia-$(Get-Date -Format HHmm)-quadros"
& $native -B -m scripts.bench_perf.api.reuse_frames --source $estudo --out $quadros
& $native -B "$estudo/run.py"
& $native -B "$quadros/run.py"
```

Usar diretórios novos. Cada `run.py` confere os hashes dos artefatos locais.
As pastas `outputs` incluem os índices de provas, as medições e os resumos.
Para navegar pelos agregados, `server_payback` indica o número de pedidos
para pagar o preparo dentro do formato. `compare` contém os cenários de
transmissão, `by_source` a conta dos dicionários e `frames` o controle
adicional de quadros independentes.
