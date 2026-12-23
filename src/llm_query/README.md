---
title: llm_query — contexto mínimo para geração e avaliação de SQL
status: experimental
tags: [llm, sql, schema]
updated: 2026-12-23
---

# Quanto contexto basta para escrever SQL?

O primeiro pedido ao banco pode ler **zero registros**. Para saber o valor dos
pedidos por país, a LLM precisa entender a medida, a unidade de cada linha e
a relação entre pedido, cliente e país. Quem calcula o valor é o banco.

O seletor e o avaliador funcionam sem importar TCF. O Shaper fornece amostras
locais de teste. Esta ferramenta de pesquisa fica fora do pacote `tcf-format`.

## Preparar o contexto

A partir do checkout, em PowerShell, execute um dos exemplos.

```powershell
$env:PYTHONPATH = "src"
python -m llm_query datasets/canonical/tpch-sf001/metadata.json "Qual o valor dos pedidos por país?"
python -m llm_query vendas.db "total por pais" --table pedidos --table clientes --table paises --glossary termos.json
```

O primeiro exemplo projeta `orders.o_totalprice`, `nation.n_name`, as chaves e a
ponte `orders → customer → nation`. Omite os nomes dos clientes. O segundo ilustra
um banco próprio. Com `--table`, a conexão abre em leitura e consulta apenas as
[declarações do SQLite](https://sqlite.org/pragma.html#pragma_table_info).
Use nomes simples e relações declaradas de uma coluna. Para chaves estrangeiras
compostas ou múltiplas no mesmo campo, o adaptador recusa a extração.

O [glossário](cases.py) registra o sentido aprovado de uma linha e os termos
de negócio. Um arquivo `termos.json` pode conter, por exemplo,

```json
{
  "pedidos": {"meaning":"uma linha por pedido", "terms":["vendas"]},
  "pedidos.total": {"meaning":"valor líquido em reais", "terms":["faturamento"]},
  "paises.pais": {"meaning":"nome do país do cliente", "terms":["país"]}
}
```

O [seletor](context.py) combina identificadores e termos sem distinguir acentos
ou caixa. Inclui chaves primárias e liga tabelas por caminhos curtos de chaves
estrangeiras. O custo é local ao catálogo. Não há garantia de mínimo global.
Uma ligação ambígua, um conceito sem correspondência ou uma regra explícita
de esclarecimento pode interromper a geração. Por exemplo, um total investido
pode exigir quantidade × custo em vez da soma de custos unitários. As duas
interpretações têm o mesmo tipo numérico.

Revise o catálogo permitido, as definições e a própria pergunta antes de
compartilhar um prompt. Nomes, constantes de negócio e estatísticas também
podem ser sensíveis. Nenhum comando abaixo envia dados a um provedor.

## Comparar modelos e contextos

O [benchmark](../../scripts/bench_llm_query.py) exporta JSONL com uma entrada por
pergunta e contexto. Sem opções, usa só metadados e o glossário. `full` contém o
catálogo de referência. `focused` contém a projeção. `--profiled` acrescenta um
terceiro contexto com faixas de tamanho e cardinalidade e presença de nulos
observados em uma amostra do Shaper. A amostra não entra no prompt. Os intervalos
descrevem o recorte, sem estimar o total populacional.

```powershell
python scripts/bench_llm_query.py tpch-sf001
python scripts/bench_llm_query.py adult-census --profiled
python scripts/bench_llm_query.py tpch-sf001 --predictions respostas.jsonl --summary --min-rate 0.8
python scripts/bench_llm_query.py tpch-sf001 --replay experiments/results/m_schema_scope/manifest.jsonl --summary
```

Para cada prompt, entregue ao provedor apenas `prompt`. Se houver `clarification`,
apresente a dúvida ao usuário. Guarde em cada linha de respostas os campos
`dataset`, `question`, `level`, `scope`, `model`, `sql` e opcionalmente
`generation_ms`. Use a mesma opção de perfil na avaliação. Uma predição por
modelo e célula, em UTF-8. Respostas ausentes contam como falhas e repetições
da mesma célula são recusadas. Use uma execução por réplica. O modo `--replay`
aceita os registros locais de M9 Adult, M-schema-scope e comerciais de SQL
quando disponíveis. Esses arquivos ficam fora do repositório público.

Os quatro níveis do [catálogo](llm_eval/question_naturalness.py) mantêm a
intenção e variam os indícios. N0 nomeia campos. N1 usa termos do domínio.
N2 expressa o objetivo de negócio. N3 exige contexto implícito. A diferença
entre níveis mistura abstração e ambiguidade. Relate as dúvidas separadamente.

1. Fixe antes da medição os requisitos por domínio e nível, orçamento, latência
   e política de esclarecimento. O valor de 0,8 no exemplo é ilustrativo.
2. Compare modelos nas mesmas perguntas, sementes, limites de geração e recursos.
   O modelo de maior capacidade oferece uma referência. Entre os que atendem
   ao piso em cada nível, escolha pelo menor custo ou menor memória medidos.
   Nomes comerciais não revelam a quantidade de parâmetros.
3. Com o modelo fixo, compare os contextos. Uma consulta pode funcionar num
   banco por coincidência. O [avaliador](evaluation.py) usa três recortes
   independentes do perfil, compara o resultado completo na ordem declarada
   e aceita um vencedor entre empates apenas nos casos assinalados.
4. Observe `outside_context`, `wrong_result`, `rejected` e `clarify`. O piso
   conta apenas respostas resolvidas corretamente. A cobertura de campos
   mede o que o SQL de referência leu. Ela não prova que a consulta gerada
   esteja correta nem que seja a mais eficiente. Passos SQLite são aproximados,
   em blocos de 100 instruções. Valide planos e índices no banco de destino.

## Limites da avaliação

A execução requer Python 3.11+ e os hubs locais. O SQL candidato roda em cópia
descartável em memória, com autorização restrita, somente leitura e limites
de instruções, texto, colunas e resultados. As funções são deliberadamente
limitadas. Uma recusa pode ser uma operação fora desse subconjunto. Para SQL
hostil use isolamento de processo e limites externos de memória e tempo.
Veja as [recomendações do SQLite](https://sqlite.org/security.html).

A comparação em múltiplos bancos segue a motivação de
[Zhong, Yu e Klein](https://aclanthology.org/2020.emnlp-main.29/).
As amostras são sorteadas, sem garantia de distinguir toda consulta incorreta.
Os bancos de perguntas são de calibração. Para certificar suficiência,
reserve novas intenções e esquemas, evite contar paráfrases como problemas
independentes e registre versão, custo e tempos de cada modelo.

[Testes](../../tests/test_llm_query.py) · [Shaper](../shaper/README.md) ·
[Escopo e pendências](../../tickets/T-RECOVER-LLM-SCHEMA-MODE.md)
