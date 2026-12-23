# Shaper

O Shaper sorteia linhas completas dos hubs SQLite locais. Use-o para testes de
massa e benchmarks no checkout do projeto. O pacote TCF distribuído não inclui
o Shaper. A localização dos hubs vem de [storage.json](../../config/storage.json).

## Reproduzir uma amostra

Com `src` no caminho de importação, execute o exemplo no ambiente do projeto.

```python
from shaper import ShapeRequest, Shaper

request = ShapeRequest(
    dataset="wine-quality", schema=["wine"], volume=1000,
    seed=301, stratify_by="variant", order="natural",
)
result = Shaper().apply(request)
rows = result.tables["wine"]
print(result.stratification_metrics())
```

Registre a versão dos dados, o pedido e a saída. Repita com outras sementes para
estimar a variabilidade. `trace` informa filtros, avisos e métricas. `stats` compara
o resultado com o hub inteiro, inclusive as tabelas excluídas por `schema`.

## O que cada controle preserva

- `schema` seleciona tabelas antes da carga. A seleção por nome está em
  [schema.py](strategies/schema.py). Cada tabela incluída cabe inteira em memória
  durante a amostragem. `join_level="flat"` pede uma junção pelas chaves declaradas.
- `compressibility_range` restringe quantis de raridade. É uma aproximação da
  dificuldade, sem garantia sobre o tamanho que o TCF vai produzir.
- `volume` aceita contagem, fração ou `None`. A seleção sem reposição aplica
  o volume uma vez por tabela, até o total disponível. A fração usa `round`.
  `stratify_by` reparte as vagas proporcionalmente e reserva ao menos uma por
  grupo quando possível. Esse mínimo pode super-representar grupos raros.
- `seed` controla o sorteio. `order` preserva a ordem de origem (`natural`),
  embaralha (`random`) ou ordena por coluna (`sorted:campo`, `reverse:campo`).
- Com `fk_preserving=True`, use tabelas normalizadas. O volume incide sobre uma
  raiz do grafo, indicada por `fact_table` ou escolhida por quantidade de chaves
  estrangeiras, número de linhas e ordem do hub. Outras raízes mantêm as linhas.
  As dimensões conservam a união das referências recebidas. Uma tabela excluída
  do esquema gera aviso. Ciclos, raiz inválida ou chave ausente dentro da seleção
  geram `ValueError`.

## Como avaliar os dados

Uma boa distribuição por grupo pode esconder combinações ausentes. Compare a
frequência dos pares relevantes com a população, a cobertura de valores raros,
os nulos, a quantidade de colunas e a ordem. A distância de variação total
(TVD) vale zero para distribuições idênticas. Uma TVD pequena pode coexistir
com combinações raras ausentes.

| Pergunta | Teste |
|---|---|
| O sorteio respeita volume, estratos, ordem e chaves compartilhadas? | [Casos pequenos e limites](../../tests/test_shaper.py) |
| As relações e distribuições se sustentam nos hubs? | [Adult Census e TPC-H](../../tests/test_shaper_scientific.py) |
| O leitor e as consultas reproduzem as linhas e frequências conjuntas? | [Adult Census, IBGE, Wine Quality, Beijing PM2.5, Online Retail e TPC-H](../../tests/test_shaper_codec.py) |

TPC-H é uma carga gerada. Os demais conjuntos servem para exercitar perfis
diferentes de dados observados. Use mensagens pequenas para testar o caminho
curto e uma amostra maior para avaliar a distribuição. Um sorteio por fonte
não permite generalizar ganhos de desempenho.

```sh
python -m pytest -q tests/test_shaper.py tests/test_shaper_scientific.py tests/test_shaper_codec.py
```

Acrescente `-m "not requires_data"` para rodar só os testes independentes dos hubs.
