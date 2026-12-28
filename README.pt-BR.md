<!-- l10n: doc_id=readme · lang=pt-BR · source_lang=en · translation_of=README.md -->
[English](README.md) · **Português**

# TCF · Tabular Compact Format

[![CI](https://github.com/LeoPR/TCF/actions/workflows/ci.yml/badge.svg)](https://github.com/LeoPR/TCF/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/tcf-format)](https://pypi.org/project/tcf-format/)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![Format](https://img.shields.io/badge/format-%23TCF1-blue)

**TCF é um formato de texto que compacta tabelas sem perder dados.**
Você pode abrir o arquivo em um editor de texto ou consultar só as
colunas de que precisa em Python.

Imagine que você salva uma cópia do cadastro de clientes toda noite.
De manhã, precisa saber **quantos clientes há em cada plano**.
Dá para responder sem reconstruir o cadastro de cada pessoa.

## Um cadastro, duas maneiras de ler

**No CSV, cada linha é um cliente.** Basta ler a linha do Diego para saber
qual é o plano dele.

```csv
cidade,plano,nome
Recife,Premium,Ana
Recife,Premium,Bruno
Recife,Premium,Carla
Natal,Premium,Diego
Natal,Básico,Eva
Natal,Básico,Fabio
```

**No TCF, os valores de cada coluna ficam juntos.** Este é o arquivo
completo da mesma tabela.

```text
#TCF1M13=cidade,16=plano,!nome
*3|Recife
*3|Natal
*4|Premium
*2|Básico
Ana
Bruno
Carla
Diego
Eva
Fabio
```

O cabeçalho lista as colunas na ordem em que aparecem.
A resposta está nas duas linhas de `plano`. `*4|Premium` indica quatro
assinaturas Premium seguidas. `*2|Básico` indica duas do plano Básico.
A ordem dos clientes permanece a mesma. Diego continua em quarto lugar,
o primeiro de Natal e o último com o plano Premium.

| JSON compacto por registro | JSON compacto por coluna | CSV | TCF |
|---:|---:|---:|---:|
| 312 B | 186 B | 136 B | **103 B** |

[Exemplo verificado](tests/test_readme_examples.py) em UTF-8, com LF entre as linhas,
sem quebra no fim do arquivo e sem compressão externa. Os valores iguais
estão juntos de propósito para ilustrar o agrupamento.

## Experimente em Python

```sh
python -m pip install "tcf-format>=1.0.1"
```

Se usa uv, rode `uv add tcf-format`. O pacote é importado como `tcf` e dispensa
dependências em tempo de execução.

Experimente contar os planos e depois descobrir quem tem o plano Premium em Natal.

```python
from tcf import decode, encode, view

clientes = {
    "cidade": ["Recife"] * 3 + ["Natal"] * 3,
    "plano": ["Premium"] * 4 + ["Básico"] * 2,
    "nome": ["Ana", "Bruno", "Carla", "Diego", "Eva", "Fabio"],
}
texto = encode(clientes)
tabela = view(texto)

print(tabela.group_count("plano"))  # {'Premium': 4, 'Básico': 2}
print(tabela.touched)               # ['plano']

premium = tabela.where("cidade", "Natal").where("plano", "Premium")
print(premium.select("nome"))       # [{'nome': 'Diego'}]

assert decode(texto) == clientes
```

Já tem uma lista de registros de `json.loads`? Passe a lista diretamente
a `encode`. O `decode` devolve a mesma estrutura recebida. Se passar o texto
JSON direto a `encode`, ele será tratado como uma única string.
[Como converter um arquivo CSV](docs/how-to/encode-csv-file.md).

## Quando vale a pena?

- **Exportações diárias e relatórios.** Procure categorias repetidas e trechos
  em comum. Mesmo endereços diferentes como `ana@example.org` e `bruno@example.org`
  têm um final que o TCF pode guardar uma só vez.
- **Consultas frequentes sobre uma tabela salva.** Use `view` para contar,
  agrupar ou filtrar antes de reconstruir as linhas.
  [Veja o que cada consulta lê](docs/reference/lazy-view.pt-BR.md).
- **APIs com respostas pequenas ou prazos curtos.** Meça o tempo nas duas pontas.
  Um registro isolado pode crescer. Gzip e Zstandard também aproveitam as
  repetições de nomes de campos do JSON.

Em [seis lotes de 1.000 registros](experiments/results/format1/README.md),
o TCF ocupou **82,9% menos bytes** no total que o JSON compacto por registro
e **59,1% menos** que o JSON por coluna, sem compressão externa. A escrita
e a leitura completa desses lotes demoraram mais que no JSON. As amostras
incluem dados gerados do TPC-H e uma tabela ordenada por UF.

[Testes de APIs e consultas](experiments/results/format1/api/README.md) ·
[Reutilização de colunas entre pedidos](experiments/results/format1/reuse/README.md) ·
[Protótipo Quick (apenas para testes)](scripts/bench_perf/profiles.py) ·
[Como inspecionar a compressão](docs/how-to/inspect-compression.md)

## Arquivos e compatibilidade

`#TCF1` identifica o formato 1.0, independente da versão do pacote. A letra
`M` indica uma tabela de colunas. Registros planos usam `R`. Dados aninhados
compatíveis podem usar `H`. Algumas colunas com tipos mistos são recusadas.
Veja as [formas de entrada e opções](docs/reference/api.md).

Atualize os leitores antes dos escritores. Para converter arquivos gravados pelo
pacote 1.0.0, preserve os originais, leia com a versão de origem e recodifique
os valores. Para entradas externas, limite o tamanho do arquivo, o tempo e
a memória do processo. A opção `max_length` limita elementos por coluna e
nível de array. A memória total precisa de um limite separado.

## Documentação

[Tutorial](docs/tutorials/getting-started.pt-BR.md) · [API](docs/reference/api.md) ·
[Formato](docs/algorithms/TCF-format.pt-BR.md) · [Filtros por natureza](docs/how-to/use-natures.md) ·
[JSON e migração](docs/reference/json-equivalence.md) · [Roadmap](ROADMAP.md) ·
[Histórico](CHANGELOG.md) · [Citação](CITATION.cff) · [Licença MIT](LICENSE)

## Agradecimentos

Projeto concebido como parte de um trabalho de conclusão de curso (TCC). Fontes de dados incluem
[UCI Adult Census](https://archive.ics.uci.edu/ml/datasets/adult) e
[TPC-H](https://www.tpc.org/tpch/) pela extensão tpch do DuckDB.
