<!-- l10n: doc_id=lazy-view · lang=pt-BR · source_lang=en · translation_of=lazy-view.en.md · synced=2026-09-01 -->
[English](lazy-view.en.md) · **Português**

> Tradução de [`lazy-view.en.md`](lazy-view.en.md). Se houver divergência, o original em inglês prevalece.

# Referência: `tcf.view` (consulta sob demanda)

`view(blob)` conecta a um blob TCF e responde perguntas sobre ele, descomprimindo só o que
cada pergunta precisa. É somente leitura: nada aqui muda o blob, o `encode` ou o `decode`.

Você chama `view()` uma vez e depois chama métodos no que ele devolve. Filtrar devolve
outro objeto com os mesmos métodos, então os filtros encadeiam.

## O que ela lê

`#TCF.8M` (multi-coluna), `#TCF.8R` (registros: a `list[dict]` retangular e plana, que desde o
[ADR-0049](../adr/0049-marcador-r-a-forma-da-entrada-e-metadado.md) é um wire multi com o
discriminador trocado), `#TCF.8H` quando é tabela retangular, e a rota de coluna única em
todas as suas formas (`#TCF.8`, `#TCF.8n`, `#TCF.8b`, `#TCF.8bB`, `#TCF.8 :spec`, e as
densas `B`/`C`), mais o wire **órfão** sem magic (`stamp=False`), lido como o `decode` o lê.
Na coluna única o nome é `"0"`, como em qualquer coluna anônima
([ADR-0029](../adr/0029-version-format-identification-semi-implicit.md)). Wires escritos por
formatos anteriores não são aceitos: para ler um, o caminho é o release que o escreveu.

> **Por que ela é barata**: a view responde pela menor evidência suficiente que já está no
> wire, do header até a materialização completa, e um caminho estrutural sempre tem de
> concordar com o fallback. O princípio, e o que "menor" promete e não promete, está em
> [`custo-da-consulta.md`](../theory/conceitos/custo-da-consulta.md).

## A superfície inteira em quatro linhas

Uma tabela pequena o bastante para ler, todas as operações sobre ela, e a saída real de
cada uma.

```python
from tcf import encode, view

tabela = {"uf":    ["SP", "SP", "RJ", "MG"],
          "valor": [  10,   20,   30,   40],
          "ativo": [True, False, True, True]}

blob = encode(tabela)         # 70 bytes
```

Esse blob, linha a linha:

```
#TCF.8M!b=uf,aN=valor,11B=ativo   header: nome, modo e tamanho por coluna.
                                  `N` e `B` são as tags de tipo, um byte cada.
SP                                corpo de `uf`: modo raw, uma linha por valor
SP
RJ
MG*4+10|\10                       corpo de `valor`: modo core. `*4+10|` é um contador:
                                  4 linhas, passo 10, começando em 10
true                              corpo de `ativo`
false
*2|^1                             `*2|` repete duas vezes; `^1` referencia o `true`
```

Agora as consultas. Repare no `report()["pct"]`, a fração do blob já materializada:

```python
v = view(blob)                        # conecta: NÃO descomprime nada

v.columns                             # ['uf', 'valor', 'ativo']    pct: 0.0
v.count()                             # 4                           pct: 0.0
v.distinct("uf")                      # ['SP', 'RJ', 'MG']          pct: 28.9
v.n_unique("uf")                      # 3                           pct: 28.9
v.sum("valor")                        # 100.0                       pct: 55.3

v.where("uf", "SP").count()           # 2
v.where("uf", "SP").sum("valor")      # 30.0
v.group_count("uf")                   # {'SP': 2, 'RJ': 1, 'MG': 1}
v.group_sum("uf", "valor")            # {'SP': 30.0, 'RJ': 30.0, 'MG': 40.0}
v.select("uf")                        # [{'uf': 'SP'}, {'uf': 'SP'}, ...]
```

`columns` e `count` leem só a estrutura, então nada é materializado. O `distinct` traz o
`uf`, o `sum` traz o `valor`, e o `ativo` nunca é tocado. É a ideia inteira desta camada.

O resto desta página é uma seção por pergunta, e depois os detalhes que só importam quando
você esbarra neles.

## Conhecer a tabela

Tudo aqui sai do header, sem custo.

| chamada | devolve | nota |
|---|---|---|
| `v.columns` | `list[str]` | nomes na ordem do header |
| `v.count()` | `int` | número de linhas |
| `v.nrows` | `int` | o mesmo número, como propriedade |
| `v.column_bytes(nome)` | `int` | tamanho **comprimido** da coluna, útil para decidir o que consultar antes de consultar |
| `v.total_bytes` | `int` | soma dos corpos |
| `v.report()` | `dict` | `{total_bytes, materialized_bytes, pct, touched, n_cols}` |

O `count` nunca materializa valor, em nenhum modo: a estrutura já declara a contagem. A
única exceção é uma tabela em que **toda** coluna é `split`, que não declara contagem em
lugar nenhum; ali ele decodifica a menor (medido: 49,7% numa tabela de 2 colunas).

`count` é cardinalidade de linhas, não contagem de payloads não vazios. Uma string vazia é
um elemento presente; `None`/`NULL` é outra convenção, de ausência. As receitas comparativas
para contar linhas, valores não nulos e strings vazias estão em
[`mimetizar-pandas-sql-polars.md`](../how-to/mimetizar-pandas-sql-polars.md). Uma coluna de
uma única string vazia é uma linha: `view(encode([""])).count()` dá `1`, e o `select()`
devolve `[{"0": ""}]`.

O `select()` sem índices confere se a coluna lida tem o número de linhas indicado
pela contagem estrutural. Divergência gera `ValueError`. Até `select([])` cria um
dicionário por linha e respeita o teto padrão de elementos. Uma projeção parcial
não valida colunas que ficaram sem leitura. Use `decode()` para validar o conjunto.

## Filtrar

```python
v.where("uf", "SP")                              # por igualdade
v.where("valor", pred=lambda x: x > 20)          # por predicado
v.where("uf", "SP").where("ativo", True)         # encadeado: AND
v.where("uf", None)                              # None casa nulo
```

O `where` devolve um objeto com os mesmos métodos de consulta, restrito às linhas que
casaram. Você pode contar, agregar, agrupar, projetar ou filtrar de novo sobre ele.

**A superfície do recorte é a da view, com uma exceção.** Desde a 0.8.4 ele também
responde `columns`, `nrows`, `agg_by`, `strict()` e a telemetria inteira (`total_bytes`,
`column_bytes`, `materialized_bytes`, `report()`), que antes só existiam na view de origem.
A telemetria é o caso que mais importa aqui, porque o filtro **é** a consulta, e o que se
quer saber depois dele é quanto ela custou:

```python
v = view(blob)
v.materialized_bytes                 # 0: nada foi aberto ainda
f = v.where("uf", "SP")
f.materialized_bytes                 # o que o filtro precisou abrir
f.sum("valor")
f.report()                           # {total_bytes, materialized_bytes, pct, touched, n_cols}
```

Isso não é conveniência: `view(blob).where(...).sum(...)` não guarda a view em lugar nenhum,
então sem a telemetria no recorte a pergunta ficava sem quem responder.

A exceção é o `group_ranges`, que **não** existe no recorte, e a ausência é decisão. Ele
devolve `{valor: (início, fim)}`, e num recorte as duas pontas seriam ambíguas: posição na
lista filtrada ou no blob? Além disso filtrar quebra a contiguidade que ele exige, então a
resposta honesta seria levantar em quase todo caso. Layout se inspeciona no blob, antes de
filtrar.

Ele descomprime **só a coluna do filtro**. Numa coluna dicionário compara contra os K
valores únicos e varre um stream de índices, sem decodificar as N linhas, e os dois
extremos nem chegam a varrer: quando nenhum único casa a resposta é vazia, e quando todos
casam a resposta é todas as linhas.

## Agregar

```python
v.sum("valor")                       # 100.0
v.min("valor")                       # 10.0
v.max("valor")                       # 40.0
v.avg("valor")                       # 25.0
v.where("uf", "SP").sum("valor")     # 30.0, só sobre as linhas que casaram
```

Vazio (`""`) e nulo (`None`) são ignorados. Valor não-numérico levanta `ValueError`, de
propósito: dado sujo não é silenciado. Sem nenhum valor numérico, `min`/`max`/`avg`
levantam e `sum` devolve `0`, que é o `sum([])` do Python e portanto um `int`.

## Valores distintos

```python
v.distinct("uf")      # ['SP', 'RJ', 'MG'], na ordem de aparição
v.n_unique("uf")      # 3
```

O `SELECT DISTINCT` e o `COUNT(DISTINCT col)`. Numa coluna dicionário os dois saem da
tabelinha de únicos que o corpo já carrega, em O(K). Eles custam coisas diferentes:
`n_unique` só precisa do tamanho dessa tabela e não constrói valor, enquanto `distinct`
constrói os K únicos, porque é isso que ele devolve.

## Agrupar

```python
v.group_count("uf")                        # {'SP': 2, 'RJ': 1, 'MG': 1}
v.group_sum("uf", "valor")                 # {'SP': 30.0, 'RJ': 30.0, 'MG': 40.0}
v.group_min("uf", "valor")                 # também group_max, group_avg

v.group_sum(["uf", "ativo"], "valor")      # GROUP BY uf, ativo: a chave é uma tupla
v.where("ativo", True).group_sum("uf", "valor")   # o WHERE ... GROUP BY
```

A família inteira também funciona depois de um `where`, e a chave de agrupamento aceita
lista de colunas.

Nulo e string vazia **formam grupo**, como em SQL e polars, diferente do default do pandas
que descarta. A chave sai no **tipo da coluna**, então numa coluna `N` as chaves são
números e numa `B` são booleanos.

Um grupo sem nenhum valor aproveitável soma `0.0`, porque a soma do conjunto vazio é zero.
Mas `min`, `max` e `avg` devolvem `None` ali, porque não há resposta, e devolver `0.0`
inventaria um valor que a coluna não contém. O grupo aparece nos dois casos, em vez de
sumir.

Se você espera o que o pandas, o SQL ou o polars responderiam,
[o guia de equivalências](../how-to/mimetizar-pandas-sql-polars.md) traz a linha de código
de cada um.

## Pegar as linhas

```python
v.select("uf")                  # uma coluna
v.select(["uf", "valor"])       # duas
v.select()                      # todas, equivalente ao decode()
v.where("uf", "SP").select()    # só as linhas que casaram
```

As linhas voltam alinhadas como dicts: a i-ésima posição de cada coluna é a linha `i`, e é
assim que um filtro numa coluna consegue agregar outra. Aqui materializar a coluna **é** o
trabalho, não overhead, porque o `select` devolve os valores. Um escalar (`str` ou `int`)
significa uma coluna; `[]` significa nenhuma.

---

As seções abaixo são detalhes. Importam quando você esbarra neles, não antes.

## Como nomear a coluna

`str` é **nome**, `int` é **posição**. A mesma regra do `schema=`
([ADR-0047](../adr/0047-schema-parametro-unico-de-spec.md): `0 <= pos < n`, sem negativo).
Uma coluna *chamada* `"2"` é achada pelo `str`; a posição 2, pelo `int`.

## Tipos, e comparar contra eles

A tabela declara o tipo de cada coluna no header (uma letra: `N` número, `B` bool, ausente
= texto), e os valores voltam no tipo em que entraram. Então a comparação é nesse tipo:

```python
v.where("valor", 30).count()     # 1   int, porque a coluna é `N`
v.where("ativo", True).count()   # 3   bool, porque a coluna é `B`
```

Uma coluna tipada **não** tira a tabela do `.8M`: o tipo custa a tag de 1 byte no header.

### Soft por padrão, strict quando você quiser

O arquivo é sempre texto, e o tipo é a leitura que o header declara. Então
`where(col, "true")` numa coluna booleana é uma intenção clara, não um erro: o valor do
filtro é lido no tipo da coluna, e a conversão fica registrada em `v.coercoes`.

<!-- doctest: raises -->
```python
blob = encode({"ativo": [True, False, True], "n": [1, 2, 3]})

view(blob).where("ativo", "true").count()            # 2, com aviso
view(blob).strict().where("ativo", "true")           # TypeError
view(blob).strict().where("ativo", True).count()     # 2, sem aviso
```

O cast é sempre do **lado barato**: converte o único valor do filtro, nunca as N linhas da
coluna.

O `.strict()` vale para a view inteira e é mão única: não existe `.soft()` de volta. Ele
afeta só o `where` (e o `where` encadeado); `select`, `sum` e a família `group_*` ignoram a
flag, porque nenhum deles recebe valor do usuário para converter.

É a política de Polars e DuckDB (que apertou na 0.10, removendo o cast implícito para
`VARCHAR`), com o padrão invertido: aqui a conveniência é o default e o rigor é opt-in,
porque no TCF o texto é o meio, não um descuido do usuário.

### As grafias de bool, e uma inconsistência

As grafias de bool em **texto** são uma lista fechada (`true/1/t/yes/sim` e
`false/0/f/no/nao/não`, ignorando caixa e espaços), no espírito do PostgreSQL. String
não-vazia **não** vira `True` por truthiness, que é a armadilha clássica do `astype(bool)`
no pandas, e o que não tem leitura possível (`"banana"` numa coluna bool) levanta
`TypeError`.

Um `int` numa coluna bool é outra história: ele passa por `bool(value)`, então `0` é
`False` e **qualquer outro inteiro** é `True`, incluindo `5` e `-1`. É a regra do Python,
não a do PostgreSQL, e é uma inconsistência com o parágrafo acima: a proteção contra
truthiness vale para texto e não vale para número.

### A coluna de UNIÃO, e os quatro modos de perguntar

Numa coluna que mistura bool e string (`#TCF.8bB`, [ADR-0039](../adr/0039-lazytype-bool-cabeca-congelada-extras.md))
a string **não** é a grafia de um bool: ela é um valor da coluna, tão legítimo quanto o
booleano ao lado. Por isso o cast acima não se aplica ali, e um valor `str` no filtro é
comparado como está, no soft e no strict.

Sobre a coluna `[True, "true", "True", "TRUE", "1", " ?", False]`:

| o que você quer | como pede | devolve |
|---|---|---|
| o **booleano** | `where(col, True)` | `[True]` |
| a **string**, como ela está | `where(col, "true")` | `["true"]` |
| tudo que **denota** o booleano | `where(col, pred=lambda x: x is True or (isinstance(x, str) and x.strip().lower() in ("true", "1", "t", "yes", "sim")))` | `[True, "true", "True", "TRUE", "1"]` |
| ignorando a **caixa** | `where(col, pred=lambda x: isinstance(x, str) and x.lower() == "true")` | `["true", "True", "TRUE"]` |

O `pred=` não passa pela coerção: ele vê o valor como o `decode` o devolve. É por isso que
os dois modos de baixo não precisam de sintaxe nova.

O `strict()` continua valendo para os outros tipos da mesma coluna: `strict().where(col, 1)`
levanta, porque `int` ainda é convertido.

> Até 2026-08-29 o filtro por string nessa coluna devolvia a linha do **booleano**, e os
> extras ficavam inalcançáveis embora `distinct` e `select` os mostrassem. A `view` lia só
> o `b` do índice 6 do header e ignorava o `B` do índice 7, que é o marcador da união.

## O que ela não faz

Não é SQL. Não há parser, joins, `ORDER BY`, `LIMIT`, expressões calculadas ou plano
multi-tabela. `OR` não existe **entre** colunas, porque encadear `where` é sempre AND, mas
dentro de uma coluna o predicado expressa OR:
`where("uf", pred=lambda x: x in ("SP", "RJ"))`.

Não lê o que não é tabela. Aninhado, ragged e campo opcional fazem a view recusar com uma
mensagem que manda usar `decode()`; um `dict` de colunas de comprimentos diferentes
(`#TCF.8H#O`) é recusado na abertura pela mesma frase. Nulo **não** é ausência:
`encode([{"a": 1}, {"a": None}])` produz um blob (`#TCF.8R5N=a...`) que a view lê como
tabela, e `select`, `where("a", None)` e `group_count` respondem o mesmo que a tabela
equivalente em `.8M`, porque desde o
[ADR-0049](../adr/0049-marcador-r-a-forma-da-entrada-e-metadado.md) é por ali que ele passa.
Wire sem magic (`stamp=False`) também é lido, espelhando o `decode`: uma coluna `"0"` de
strings.

> **Por que a distinção existe, e como se pergunta por cada caso**: uma célula pode estar em
> três situações (tem valor, existe e é nulo, não existe), e a tabela só tem duas. A teoria,
> o vocabulário com fonte e os defaults propostos estão em
> [`docs/theory/tres-blocos/`](../theory/tres-blocos/INDEX.md). Nada de lá está implementado:
> esta página descreve o que a view faz hoje.

## Como ler o `report()`

O `materialized_bytes` é **grosso de propósito**: conta o corpo inteiro de uma coluna assim
que ela é tocada. Então um `where` num dicionário, que constrói só os K únicos, mostra o
mesmo número de um `select`, que constrói as N linhas. Use `touched` para ver *quais*
colunas uma consulta alcançou; para o custo fino de cada caminho, as medições por operação
estão em [`consultar-sem-decodificar.md`](../how-to/consultar-sem-decodificar.md). O ajuste está registrado para o `.9`.

## Onde ela ganha

O custo medido por operação e por modo de coluna, como a largura da tabela muda a resposta, e
por que o encadeamento não reduz o que vem depois:
[`onde-a-view-ganha.md`](../theory/desempenho/onde-a-view-ganha.md).

## Layout ordenado · **experimental**

Duas chamadas para uma chave cujos grupos estão **contíguos** no blob. Elas podem evoluir no
H-QUERY-04 (0.9).

| chamada | devolve | nota |
|---|---|---|
| `group_ranges(chave)` | `dict[str,(ini,fim)]` | intervalos contíguos por grupo; `ValueError` se a coluna não está agrupada |
| `agg_by(chave, col=None, op="count")` | `dict` | group-by por slice quando os grupos estão contíguos, e pelo caminho order-free quando não estão; `op` ∈ `count/sum/min/max/avg` |

A pré-condição é **contiguidade**, não o `sort_by`: uma tabela que por acaso já está contígua
funciona sem nunca ter sido ordenada. O caminho inverso é que deixou de valer. Desde o
[ADR-0050](../adr/0050-sort-by-vira-candidato-o-floor-decide.md) a ordenação é um
**candidato**: o encoder emite as duas versões e fica com a menor, então pedir `sort_by` não
garante o layout. O exemplo abaixo é exatamente esse caso.

```python
from tcf import decode

blob = encode({"cliente": ["Ana","Bruno","Ana","Bruno"],
               "qtd": ["1","2","3","4"]}, sort_by="cliente")

decode(blob)["cliente"]                        # ['Ana', 'Bruno', 'Ana', 'Bruno']
view(blob).agg_by("cliente", "qtd", "sum")     # {'Ana': 4.0, 'Bruno': 6.0}
```

Ordenar essa tabela não encolheria o wire (46 bytes dos dois jeitos), então o encoder não
ordenou, e a tabela volta na ordem de entrada. O `agg_by` responde o mesmo de qualquer forma:
quando a chave não está contígua ele cai no caminho order-free sozinho, e **nunca levanta por
causa do layout**. Isso não custa nada, porque o caminho por intervalos, medido, não é mais
barato que o order-free.

O `group_ranges` continua **estrito de propósito**. Ele é o inspetor de layout, e a pergunta
"esta coluna está agrupada?" precisa de resposta honesta, então sobre o mesmo blob a resposta
certa é levantar:

<!-- doctest: raises -->
```python
view(blob).group_ranges("cliente")     # ValueError: a coluna não está agrupada
```

Quem precisa do layout de verdade ordena as linhas na origem, antes de encodar. O trade-off
do `sort_by` está em [encode-knobs.md](encode-knobs.md).

## Estabilidade

Tudo acima, exceto o layout ordenado, é **estável**: `columns`, `count`, `nrows`,
`column_bytes`, `total_bytes`, `report`, `where`, `select`, os agregadores, `distinct`,
`n_unique` e a família `group_*`. `group_ranges` e `agg_by` são **experimentais**.

Os objetos que `view()` e `where()` devolvem (`LazyTCF` e `Filtered`) não são para ser
construídos diretamente; o ponto de entrada é `view(blob)`.

## Ver também

- O que dá para perguntar, com o custo medido de cada pergunta: [`consultar-sem-decodificar.md`](../how-to/consultar-sem-decodificar.md)
- Obter o comportamento de pandas, SQL ou polars: [`../how-to/mimetizar-pandas-sql-polars.md`](../how-to/mimetizar-pandas-sql-polars.md)
- Knobs do encode (`fallback`/`sort_by`): [encode-knobs.md](encode-knobs.md)
- Formato (modos `!`/`@`/`%`): [../algorithms/TCF-format.md](../algorithms/TCF-format.md)
- Implementação: [`src/tcf/view.py`](../../src/tcf/view.py)
