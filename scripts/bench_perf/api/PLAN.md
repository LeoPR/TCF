# Protocolo de triagem de APIs com TCF 1.0

**Piloto exploratório** · contrato [#TCF1](../../../docs/adr/0053-assinatura-publica.md) ·
[perfis de uso](../../../tickets/T-STUDY-USE-PROFILES.md) · H-PROFILE-01, H-QUERY-04, O-FMT-08.
Alvo do ensaio é o pacote 1.0.1. Não alterar o codec para favorecer o teste.

## 1. Que tráfego representar

A [Cloudflare](https://blog.cloudflare.com/landscape-of-api-traffic/) observou
53,4% POST e 44,4% GET em seu recorte publicado em 2022. Entre JSON e XML,
JSON predominou em chamadas, com distribuição de bytes diferente. O [levantamento
Postman 2025, p. 22](https://voyager.postman.com/doc/postman-state-of-the-api-report-2025.pdf#page=23)
registra adoção declarada de REST por 93% e de webhooks por 50% dos respondentes.
São fontes, épocas e denominadores distintos. Um POST pode ser uma consulta.
Nenhum desses percentuais serve de peso mundial por função, tamanho ou setor.

Extrair contratos de uso e preenchê-los com dados dos hubs locais. Não atribuir
a esses serviços os dados simulados nem inferir a distribuição de um cliente.

| Uso | Contrato de referência | Simulação |
|---|---|---|
| GET unitário | [Recurso do GitHub](https://docs.github.com/en/rest/issues/issues#get-an-issue) | Um objeto, distinto de um array com um elemento |
| GET de lista | [GitHub Issues](https://docs.github.com/en/rest/issues/issues#list-repository-issues) | Lista plana de 30 por padrão, teto de 100, e minilotes de 1, 5 e 10 |
| GET paginado | [Stripe Customers](https://docs.stripe.com/api/customers/list) | Objeto com `data` de 10 itens, `has_more`, `object` e `url` |
| POST de evento | [Webhooks Stripe](https://docs.stripe.com/webhooks) | Um evento com objeto aninhado e confirmação sem corpo |
| Objeto local ou recebido para consulta | [API de leitura](../../../docs/reference/lazy-view.pt-BR.md) | Contar, agrupar, projetar, filtrar e somar quando houver coluna numérica |
| Exportação | Sensibilidade, fora da paginação comum | 1.000 linhas completas e 10.000 com projeção estreita |

Os dois lados precisam aceitar a codificação. Tratar JSON como obrigatório
quando o endpoint externo assim exigir. Nenhum POST a serviços reais.
Listas e eventos não representam binários, SSE, XML, toda a semântica de
GraphQL, autenticação, múltiplos clientes ou lotes arbitrariamente grandes.

## 2. Hipóteses anteriores à execução

- Repetir nomes em JSON de registros custa trabalho e espaço proporcionais a
  linhas × soma dos comprimentos dos nomes. O agrupamento por coluna paga
  nomes e fronteiras uma vez. Para um objeto o custo fixo pode dominar.
  O controle de JSON colunar deve incluir transposição e reconstrução.
- RLE tem varredura linear no conteúdo e no número de linhas. Para um bloco de
  k ocorrências e uma unidade de u bytes incluindo LF, só poupa quando o
  marcador custa menos que (k−1)u. Permutar as mesmas linhas separa ordem de
  cardinalidade. A busca de afixos e composições depende também de quantos
  candidatos e fragmentos são examinados. Número de chamadas não mede o
  trabalho interno. Evitar inferir classe assintótica por ajuste de curva.
- Escrever uma vez para muitas leituras amortiza a escrita. COUNT pode
  percorrer só estrutura, mas abrir a view pode copiar o texto e contar pode
  percorrer uma coluna inteira. Materializar todo o resultado tem limite
  inferior proporcional ao volume entregue. Comparar também com JSON já lido.
- O gzip também explora chaves repetidas. Vantagem em texto não implica
  vantagem após gzip. Se o corpo não diminui e o custo adicional é positivo,
  nenhuma banda finita torna vantajosa a troca sob o modelo de uma ida e volta.

## 3. Matriz e controles

1. **Formato × implementação, escrita.** JSON compacto e TCF padrão, cada um
   com caminho Python e com aceleração disponível. JSON desliga o escritor
   nativo e o escape C. TCF alterna apenas o detector HCC. Verificar
   identidade byte a byte dentro de cada formato. Relatar a razão de razões
   (TCF/JSON acelerados)/(TCF/JSON Python). O contraste mede sensibilidade à
   aceleração assimétrica neste runtime. Não identifica custo universal do
   algoritmo nem prediz Rust.
2. **Política × detector dentro do TCF.** Seq-RLE ligado ou desligado ×
   detector Python ou Cython, mesmas linhas. Verificar recuperação para cada
   célula, inclusive se as políticas escolherem textos distintos. Medir chamadas
   de pré-análise, OBAT e HCC em passagem separada. Aplicar na primeira
   página de 30 de cada fonte e em controles sintéticos.
3. **Formato × compressão HTTP.** JSON UTF-8 compacto e TCF Python da wheel
   em identidade ou gzip nível 6. Incluir JSON colunar e quick experimental nas
   listas planas. Total = escrita até bytes + leitura desde bytes, sem I/O.
   Balancear as alternativas na ordem das chamadas por sorteio em cada bloco.
   Registrar parede e amostras brutas. Alocações Python por tracemalloc em
   execução separada, sem confundir com RSS. CPU agregado em bloco separado
   se o relógio comportar. Manter GC comum. Testar sem rede primeiro.
4. **Reuso e consultas.** Uma chamada em processo quente, arranque de novo
   processo, muitas leituras do mesmo corpo, resposta pronta e consulta com
   estado preparado. Em uma consulta nova incluir parser ou abertura da view.
   Em reuso reter também os objetos JSON. Comparar com solução de referência
   sobre linhas, inspecionar colunas tocadas. Medir filtros no grupo modal,
   raro e ausente. Não comparar `count` com descarga completa como se fossem
   o mesmo resultado.
5. **HTTP.** Servidor efêmero em processo separado em loopback, HTTP/1.1
   sequencial. Separar serialização do servidor, resposta pré-calculada,
   processamento do cliente e tempo total. Sem banco no caminho cronometrado.
   Medir serviço equivalente e resposta pronta, sem somar duas vezes a
   transferência local. Para internet simular RTT de 5/40/150 ms e banda
   de 1/10/100 Mbit/s. Modelo de conexão reutilizada e uma troca sem fila:
   T = RTT + processamento de aplicação + 8 × bytes do corpo / banda.
   Cabeçalhos, TLS, perdas e controle de congestionamento ficam fora.
   O limiar em Mbit/s para poupança S em bytes e custo extra D em ms é
   0,008 S/D quando ambos positivos. RTT comum cancela no contraste
   absoluto. Não somar RTT ao loopback como se fosse o tempo observado na WAN.

## 4. Delineamento e inferência

- Seis fontes observadas (Adult, IBGE, Wine, Beijing, Online Retail, Receita)
  e TPC-H gerado em separado. O Shaper carrega a população de cada tabela
  uma vez, seleciona linhas inteiras sem reposição e embaralha com semente.
  Página aleatória como referência. Medir distância de variação total das
  frequências de grupo e pares, nulos, largura e cardinalidade. Contraprova
  estratificada e ordenada em separado. Não esconder viés de amostras pequenas.
- Painel de 1, 5, 10, 30 e 100 linhas com três sementes por fonte. Para 30
  usar sete sementes. Para 1.000 e bordas um sorteio de caracterização.
  Gerar extremos com viés explícito para repetição, ruído, regularidade,
  permutação, escapes, nulos e largura. Manter controles sintéticos separados.
- **Primário** razão dos bytes TCF+gzip / JSON+gzip em páginas de 30.
  Para cada fonte usar a mediana das sete razões pareadas. Teste exato de
  sinais bicaudal contra 1, alfa 0,05, excluindo empates e TPC-H. Relatar
  vitórias, derrotas e magnitude, inclusive extremos. Com seis fontes o menor
  p possível é 0,03125. Sob independência e sinais equiprováveis, [mínimo,
  máximo] cobre a mediana com 96,875% no modelo contínuo. Fontes de
  conveniência limitam a interpretação. Sem extrapolar à população de APIs.
- Secundários descritivos. Usar cinco repetições quentes por célula pequena,
  três em volume, depois mediana por entrada e por fonte, pesos iguais.
  Latência de cada chamada é individual, sem dividir um lote por N como
  substituto do shot. Não anunciar p99 com poucos pontos. Variar a ordem
  e medir deriva. A repetição técnica não aumenta o N de fontes.
- Só incluir números depois de reconstruir arquivos e conferir conteúdo,
  tipos, chaves e ordem. Marcar falhas, não descartar pares ruins. Guardar
  dados e provas locais, publicar só agregados sem registros individuais.
  Congelar este plano em disco antes da coleta. Descrever desvios no resultado.

## 5. Critérios para avançar

Priorizar uma mudança pela redução do tempo até o resultado sob orçamento de
memória e representação exigida. Medir o custo de decidir se vale aplicá-la.
Repetir em amostras independentes, outras máquinas e um serviço real com TLS,
concorrência, banda controlada, filas e consultas a banco antes de recomendar
implantação. Repetir com a mesma política em implementações completas para
comparar linguagens. O piloto não altera o contrato nem promove quick para a API.
