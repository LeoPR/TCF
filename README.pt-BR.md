<!-- l10n: doc_id=readme · lang=pt-BR · source_lang=en · translation_of=README.md -->
[English](README.md) · **Português**

# TCF · Tabular Compact Format

[![CI](https://github.com/LeoPR/TCF/actions/workflows/ci.yml/badge.svg)](https://github.com/LeoPR/TCF/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/tcf-format)](https://pypi.org/project/tcf-format/)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![Format](https://img.shields.io/badge/format-%23TCF1-blue)

**Guarde registros em texto UTF-8 compacto e consulte colunas com Python.**
O TCF agrupa valores por coluna, grava os nomes uma vez e usa referências curtas
para trechos repetidos. A instalação não exige dependências em tempo de execução.

Em [seis amostras de 1.000 registros](experiments/results/format1/README.md),
o TCF ocupou **82,9% menos espaço** no total que o JSON compacto de registros.
A escrita consumiu mais tempo. Comece por tabelas que você grava uma vez e consulta
várias vezes. Meça as duas pontas antes de colocar o TCF no caminho de uma requisição.

## Dos registros JSON ao TCF

```sh
python -m pip install "tcf-format>=1.0.1"
```

```python
import json
from tcf import encode, decode, view

message = '[{"city":"Recife","count":2},{"city":"Recife","count":3},{"city":"Natal","count":4}]'
rows = json.loads(message)
wire = encode(rows)
assert decode(wire) == rows

table = view(wire)
assert table.group_count("city") == {"Recife": 2, "Natal": 1}
assert table.where("city", "Recife").select() == rows[:2]
print(wire)
```

```text
#TCF1R10=city,!5N=count
*2|Recife
Natal
2
3
4
```

`#TCF1` identifica o formato 1.0. `R` indica que a leitura devolve registros.
`10` é o tamanho hexadecimal da coluna de cidades em UTF-8. `*2|Recife` representa
duas ocorrências consecutivas. `!5N=count` declara uma coluna numérica literal
de cinco bytes. A última cidade termina com uma quebra de linha. Em outra tabela,
a coluna seguinte pode começar no meio da linha.

Se você já tem os registros em memória, use `encode(rows)` diretamente. Passar uma string
JSON codifica uma única string. Para devolver JSON, use `json.dumps(decode(wire))`.

## O que o escritor faz

O OBAT encontra prefixos e sufixos reutilizáveis. O HCC combina fragmentos e representa
repetições. O escritor também pode escolher colunas literais, dicionários e divisão
estrutural. Um lote curto ou irregular pode crescer com os nomes, tipos e limites de colunas.

| Entrada | Comportamento |
|---|---|
| Lista de registros | Registros planos retangulares usam `#TCF1R`. Chaves ausentes e valores aninhados podem exigir a rota hierárquica. |
| Dicionário de colunas | `#TCF1M` mantém nomes e tipos numéricos, booleanos e textuais. |
| Dados aninhados | `#TCF1H` descreve a estrutura. Consultas seletivas exigem uma forma tabular suportada. |
| Coluna textual | Por padrão, `#TCF1` seguido de LF e do corpo. Preserve a assinatura nos arquivos. |

Algumas misturas de tipos na mesma coluna são rejeitadas. As opções padrão preservam nomes e ordem.
Consulte os [filtros de strings estruturadas](docs/how-to/use-natures.md) e as
[opções de escrita](docs/reference/encode-knobs.md).

## Espaço e tempo

Python 3.13, wheel universal, seis lotes de 1.000 registros, cinco chamadas por operação.
O espaço é a soma em UTF-8. O tempo é a mediana das razões de cada fonte sobre JSON compacto.
Quanto maior a razão, mais demorada a chamada. Cada lote foi reconstruído e conferido antes da medição.

| Escritor | Total em bytes | Tempo de escrita | Tempo de leitura completa |
|---|---:|---:|---:|
| JSON compacto | 1.341.270 | 1× | 1× |
| TCF | 228.722 | 151,77× | 10,69× |
| quick experimental | 433.679 | 2,04× | 7,93× |

**Quanto vem da organização?** O mesmo JSON organizado por colunas ocupa 559.173 bytes.
Comparados a essa base, o padrão economizou 59,1% e quick economizou 22,4%.
Esse controle mede apenas tamanho.

### O que quick testa

O [protótipo](scripts/bench_perf/profiles.py) pula a busca por fragmentos.
Grava colunas literais e tenta RLE de repetições consecutivas sob uma condição barata.
O leitor padrão aceita os dois resultados. **Quick é experimental e fica fora da API
instalada.** Aceita menos tipos de entrada. Mesmo com escrita mais rápida, a leitura
completa pode custar mais que a do TCF padrão.

A amostra inclui TPC-H gerado e uma tabela ordenada por UF. O JSON repete os nomes dos campos.
Forma, ordem e cardinalidade influem nos resultados.
[Veja os 12 casos, tempos absolutos e comparação com Cython](experiments/results/format1/README.md).

## Leitura de arquivos

O formato 1.0 começa em `#TCF1`. O pacote pode evoluir de forma independente.
**Atualize os leitores antes dos escritores.** Use o leitor de origem para converter arquivos
gravados pelo pacote 1.0.0. Preserve os originais e recodifique os valores recuperados.
Trocar o cabeçalho manualmente pode corromper dados.

Para arquivos externos, limite entrada, tempo e memória do processo. `decode(max_length=...)`
limita elementos por coluna e nível de array. Não limita a memória total.

## Documentação

[Tutorial](docs/tutorials/getting-started.pt-BR.md) · [API](docs/reference/api.md) ·
[Consultas](docs/reference/lazy-view.pt-BR.md) · [Formato](docs/algorithms/TCF-format.pt-BR.md) ·
[JSON e migração](docs/reference/json-equivalence.md) · [Roadmap](ROADMAP.md) ·
[Histórico](CHANGELOG.md) · [Citação](CITATION.cff) · [Licença MIT](LICENSE)

## Agradecimentos

Projeto concebido como parte de um trabalho de conclusão de curso (TCC). Fontes de dados incluem
[UCI Adult Census](https://archive.ics.uci.edu/ml/datasets/adult) e
[TPC-H](https://www.tpc.org/tpch/) pela extensão tpch do DuckDB.
