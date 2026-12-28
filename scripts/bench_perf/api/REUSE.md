# Protocolo de reutilização e custo por consumidor

Pergunta do [roadmap](../../../ROADMAP.md) e do
[estudo de perfis](../../../tickets/T-PERF-BORDAS-E-MODOS-09.md).
Dois ensaios exploratórios fora do núcleo. Referência de formato `#TCF1`,
H-QUERY-04, H-PROFILE-01 e B1 entre sessões. Um dicionário treinado no
transporte testa a economia do contexto, sem atribuí-la ao tokenizador.

## A. Um painel sobre uma tabela estável

Reutilizar o primeiro sorteio de 1.000 linhas das seis fontes observadas
do [painel de APIs](PLAN.md). Validar hashes e reconstruções. Um serviço
recebe pedidos de dois campos em ordens e combinações diferentes. Manter
a ordem das linhas. Escolher o campo de grupo, seu par e o primeiro outro
campo por ordem do esquema. Testar três pares ordenados em ciclo.

1. Comparar JSON de registros, JSON colunar, quick e TCF. Todos entregam os
   mesmos registros. Comparar produzir do zero, preparar as colunas uma vez
   e montar as respostas com cópia, e armazenar a resposta exata. Para JSON
   de registros testar escrita direta e resposta pronta. Incluir transposição,
   seleção, cabeçalho e materialização quando aplicáveis. Contar bytes retidos
   nos fragmentos, além do tempo de preparo. Não alterar o codec.
2. Comparar sem compressão de transporte e com Zstandard nível 3 nos dois
   lados. Cobrar a compressão na montagem de fragmentos. No corpo pronto,
   cobrar a descompressão e o consumo. Medir separadamente a consulta de
   agrupamento sobre o corpo completo, com a representação colunar do JSON
   diretamente, sem reconstrução de linhas. Incluir o controle que envia
   somente a resposta agregada, caso o cliente queira apenas a contagem.
3. Projetar processamento e transferência em 1, 10 e 100 Mbit/s. Mesma
   ida e volta, sem filas. A preparação é paga uma vez por atualização.
   Examinar 1, 10, 100 e 1.000 pedidos entre atualizações. Comparar sempre
   com o melhor controle JSON elegível na mesma carga. Identificar diferenças
   pequenas e casos contrários. Uma resposta exata em cache é um controle
   distinto de uma projeção nova.

## B. Respostas diferentes do mesmo assunto

Shaper, 1.920 linhas por fonte em um sorteio sem reposição, semente
específica do conjunto mais 2.700. Sessenta e quatro páginas de 20 para
treino e 32 páginas disjuntas por posição para avaliação. A ordem sorteada
simula a estabilidade do contrato. Não testa deriva temporal nem isolamento
entre usuários. Treinar um dicionário Zstandard por fonte e representação,
alvo de 4 KiB, e congelar. Nenhum dado de avaliação entra no treino.

- Contrastar representação × dicionário por pares com Zstandard nível 3,
  incluindo JSON colunar. Medir custo de treinamento, escrita, consumo e
  tamanho. Reabrir o dicionário gravado e exigir reconstrução de cada página.
- Cobrar um envio integral por consumidor e versão. Para um mesmo fluxo com
  32 páginas, testar 1, 4 e 32 consumidores novos, além do caso residente.
  O identificador nativo integra o quadro. Sensibilidade a mais 64 bytes
  de negociação por página. Esse valor é uma hipótese e não uma medida HTTP.
  Mostrar em quantas páginas o saldo de bytes mudaria de sinal se o tráfego
  continuasse com a mesma média. Nenhuma previsão de adesão de clientes.
- Usar dados locais, sem conexão externa e sem distribuir dicionários.
  A hipótese 2.0 de reaproveitar tokens do OBAT entre sessões exige outro
  protótipo e um protocolo de isolamento, versão, expiração e recuperação.

## Evidência e limites

Gravar entradas, arquivos intermediários e contraprovas. Validar o valor
tipado e a ordem antes de relatar tamanho. Sortear a ordem das alternativas
por bloco, aquecer, medir cinco repetições nas projeções e três nas páginas
de avaliação. Agregar por entrada e depois por fonte com pesos iguais.
Decisão descritiva, sem selecionar novas hipóteses confirmatórias pelas
vitórias observadas. Os grupos não são clientes reais. Tempo em aplicação
e transferência modelada ficam separados de HTTP e banco.
