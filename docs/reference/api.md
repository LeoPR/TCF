# API pública do TCF: superfície de entrega (reference)

**Fonte única da superfície pública.** Se um símbolo não está aqui, **não é API**, é interno
(prefixo `_`) ou acessório (gadget fora do `src/tcf`). Objetivo: zero deslize de leitura sobre "o
que o dev usa". Contrato de tipos vive nos testes (`tests/test_multi_col_rt.py`, `test_core_rt.py`,
`test_hierarchical_rt.py`, `test_f0_boundary_fixes.py`).

```python
from tcf import encode, decode, view, SideOutputs, PipelineConfig, build_schema
from tcf import SPEC_CPF, SPEC_CNPJ, SPEC_IP, SPEC_DATA_ISO, SPEC_INT_PAD, SPEC_REGISTRY
from tcf import TemplatedCheckedSpec, TemplatedPaddedSpec
```

| símbolo | papel |
|---|---|
| **`encode(data, **kwargs)`** | dataset → wire `str`. **Porta única de encode**; rota por TIPO (tabela abaixo). |
| **`decode(str)`** | wire → dataset. Auto-rota pelo magic (`#TCF1M`/`#TCF1R`/`#TCF1H`/`#TCF1`/órfão). |
| **`view(...)` · `LazyTCF` · `Filtered`** | consulta lazy read-only: `#TCF1M`, `#TCF1R`, `#TCF1H` retangular (nulo denso incluso), a rota de coluna única e o órfão (ver [`lazy-view.md`](lazy-view.md) e [`consultar-sem-decodificar.md`](../how-to/consultar-sem-decodificar.md)). |
| **`SideOutputs`** | telemetria opt-in (`encode(x, side_outputs=so)`). |
| **`PipelineConfig`** | toggles do pipeline flat (`encode(x, layers=cfg)`). |
| **`build_schema` · `TableSchema` · `ColumnSchema`** | schema per-tabela. |
| **specs** (`SPEC_CPF/CNPJ/IP`, `TemplatedCheckedSpec`, `TemplatedPaddedSpec`) | naturezas opt-in. Os 5 do registry são públicos (`SPEC_REGISTRY` mapeia nome→spec). O **`SPEC_CNPJ` é alfanumérico** (IN RFB 2.229/2024) e cobre também o numérico, que compacta em 7 chars byte-idênticos ao wire histórico. Não há spec numérico separado ([ADR-0044](../adr/0044-cnpj-um-so-alfanumerico.md)). |

> **Não existe `encode_hierarchical` público** (Passo 2, 2026-07-23). O hierárquico `#TCF1H` é
> alcançado por `encode()` roteando entrada aninhada, simétrico ao `decode`. A capacidade/wire é a
> do [ADR-0033](../adr/0033-hierarchical-codec-weld.md); só a porta mudou.

## Dispatch de `encode(data)`: por tipo de entrada (type-coherent)

| entrada | rota | wire |
|---|---|---|
| `list[str \| None]` (str e/ou null), **vazia inclusive** | single-col flat | `#TCF1` (6 B, **default**; ADR-0034) |
| `list[bool \| None]` · `list[int \| float \| None]` | single-col **tipada** | `#TCF1b` · `#TCF1n` |
| `dict[str, list]` retangular, **0 linhas inclusive**, cada coluna de **um tipo escalar só** (str, bool ou número; `None` convive com qualquer um) | multi-col flat | `#TCF1M` |
| `list[dict]` **retangular e plana**: mesmas chaves na mesma ordem, célula escalar, sem `\n`/`\r` em nome ou valor | multi-col flat, com a **forma de origem** registrada no header | `#TCF1R` ([ADR-0049](../adr/0049-marcador-r-a-forma-da-entrada-e-metadado.md)) |
| `list[dict]` **fora dessa peneira** (ragged, sem chave como `[{}]`, aninhada, array na célula, `\n`/`\r` em nome ou valor) · `dict` com valor escalar/aninhado · dict **ragged** · lista de listas · escalar solto · `{}` | hierárquico | `#TCF1H` (`#D`/`#E`/`#O`/`#V`) |
| `list[bool \| str \| None]` com **≥1 bool E ≥1 str** | single-col **lazytype** | `#TCF1bB` (ADR-0039) |
| tipo não-JSON (bytes, tuple, função, objeto custom) · chave de objeto não-`str` · **array de tipos mistos** (union) **fora** da união bool+str · `\n`/`\r` em valor de `list[str]` ou em valor ou nome de coluna de `dict` retangular | **fail-loud** | nenhum (ensina a converter/separar) |

> **Tabela de 0 linhas (2026-08-26).** `{"v": []}` sai em `#TCF1M@v` + `0` (12 B), e não
> mais em `#TCF1H` (18 B). O corpo `@` conta linhas por `len(stream) // width`, e não por
> separador, então stream vazio diz **zero** sem colidir com *uma linha vazia* (que sai no
> modo `!`, com corpo de zero byte). Antes disso, tirar a última linha fazia o wire **crescer**.
> O `#TCF1H` continua dono do **ragged** e do `{}`. Uma spec declarada numa coluna de 0 linhas
> continua **fail-loud**: não há valor a transformar, e aplicar calado esconderia a
> declaração.

Uma coluna plana aceita texto, booleanos ou números. `None` é preservado em
todas as rotas e permanece distinto de `""`. A união de booleanos e texto
em lista usa `#TCF1bB`.

Subclasses de `str`, `int` e `float` são gravadas pelo valor JSON de base.
Por exemplo, um membro de `IntEnum` com valor `3` volta como o inteiro `3`.
Para reconstruir a classe Python, a aplicação precisa conhecer essa classe.

Com `drop_names=True`, a primeira coluna recebe o nome posicional `"0"`.
Se houver apenas uma coluna, o tipo continua valendo mesmo quando o
cabeçalho também informa o `schema`. Tanto `view` quanto `decode` usam
esse nome e esse tipo.

### Tags de tipo do single-col

| tag | tipo | emitida? |
|---|---|---|
| *(nenhuma)* | string, o tipo **implícito por exclusão** | sim (default) |
| `b` | bool; três modos depois da tag: `b1`, `b2`, `bB` (abaixo) | sim |
| `n` | número (int/float, uma tag só como no JSON) | sim |
| `s` | string **explícita** | **não**: decoda, mas o encoder usa a forma implícita |

#### Os três modos da tag `b`

| modo | domínio | quando |
|---|---|---|
| `b1` | `{false, true}`, 1 bit/símbolo | bool **sem** null; compete no FLOOR |
| `b2` | `{null, false, true}`, 2 bits/símbolo, cabeça **congelada e implícita** (nunca viaja) | bool **com** null |
| `bB` | cabeça congelada `null=0/false=1/true=2` + **extras str declarados** a partir do slot 3 | união `{bool, str, None}` com ≥1 bool E ≥1 str |

Verificável (o modo aparece depois de `b`):

```python
encode([True, False] * 12).splitlines()[0]          # '#TCF1b118'
encode([True, False, None, True] * 6).splitlines()[0]  # '#TCF1b218'
encode([True, "abc", False]).splitlines()[0]        # '#TCF1bB23'
```

O `bB` é o **único** candidato que preserva o tipo na união, e por isso emite direto, sem
passar pelo `min()`. As demais uniões escalares (`int+str`, `bool+int`, …) seguem fail-loud.

> **A união bool+str é do single-col, e só dele (2026-08-27).** `{"v": [True, "x"]}` e
> `[{"v": True}, {"v": "x"}]` **levantam**: o `#TCF1M` e o `#TCF1H` não têm esse discriminador e
> recusam toda coluna de tipos mistos, pelo mesmo juiz. Estender a união às outras duas
> famílias, ou removê-la do single-col, é decisão de formato do `.9`
> ([`BUG-ENCODE-VAZIO-EM-COLUNA-TIPADA`](../../tickets/BUG-ENCODE-VAZIO-EM-COLUNA-TIPADA.md)).

**NaN/±Inf ficam fora** (RFC 8259) nas duas pontas: o encoder recusa e o decode também.

**Contrato da série 1.x**

`encode([])`/`encode({})` são **representáveis**. `encode([1,2,3])`
**preserva o tipo** (volta `int`, não `"1","2","3"`). coluna com `None`/int não é
stringificada. `tuple`/`bytes` no lugar de lista dão **fail-loud** de tipo.

| entrada | wire real | rota |
|---|---|---|
| `encode([])` | `'#TCF1\n'` (6 B) | single-col flat, **não** `#TCF1H`, **não** `#D0` |
| `encode({})` | `'#TCF1H#E\n'` (10 B) | `#TCF1H` |
| `encode([1,2,3])` | `'#TCF1n…'` | single-col **tipada** (tag `n`), não `#TCF1H` |
| `encode([1, None])` | `'#TCF1n…'` | single-col tipada |
| `encode([True, None])` | `'#TCF1b…'` | single-col tipada |
| `encode(["x", None])` | `'#TCF1…'` | single-col flat (slot 0 = null) |
| `{"a": ["x", None]}` | `'#TCF1Ma\nx\n0\n'` (13 B) | multi-col flat `#TCF1M`, **não** `#TCF1H`: o null ocupa o slot 0 da coluna |

O tipo é preservado nos sete casos (round-trip validado); o que muda é **por qual rota**.

### Coluna de tipos mistos

O TCF pede **uma coluna, um tipo**, e é assim que ele consegue guardar o tipo no header em
vez de repeti-lo em cada célula. Coluna misturada é anomalia de origem, e o lugar de
resolvê-la é a fonte do dado.

Ainda assim uma união aparece, e o formato tem uma resposta por família:

| entrada | o que acontece |
|---|---|
| `encode([True, "x"])` | emite `#TCF1bB` e **preserva os dois tipos**, com um aviso de coluna mista |
| `encode({"v": [True, "x"]})` | **fail-loud**: `tipos escalares MISTOS` |
| `encode([{"v": True}, {"v": "x"}])` | **fail-loud**, a mesma mensagem |
| qualquer outra união escalar (`int+str`, `bool+int`, …) | **fail-loud** nas três |

A capacidade da primeira linha existe por um motivo estreito, e ele está em
[ADR-0039](../adr/0039-lazytype-bool-cabeca-congelada-extras.md): o domínio do booleano é
fechado e conhecido (`null`, `false`, `true`), então ele cabe numa cabeça implícita que
nunca viaja no wire, e as strings ficam ao lado como extras declarados. Um `int` não tem
domínio fechado, e é por isso que a união com ele não tem rota.

O aviso da primeira linha existe porque a mesma coluna passa ou não passa conforme a forma
de entrada, e quem escreve o código merece saber disso antes de descobrir na outra ponta.

Para consultar uma coluna dessas, os quatro modos estão em
[`lazy-view.md`](lazy-view.md#a-coluna-de-união-e-os-quatro-modos-de-perguntar). Para
comparar com o que outras ferramentas fazem,
[`mimetizar-pandas-sql-polars.md`](../how-to/mimetizar-pandas-sql-polars.md).

## kwargs de `encode` por rota

- **`side_outputs`**, **`schema`**: valem em **todas** as rotas. O `schema` é o parâmetro
  **único** de spec ([ADR-0047](../adr/0047-schema-parametro-unico-de-spec.md)): aceita
  `"cpf"` (nome do registry), objeto spec, ou `{coluna: spec}` com chave `str` (nome) ou
  `int` (posição). É incremental: sem ele, toda coluna é string semântica.
- **`parallel`, `layers`, `fallback`, `min_header`, `min_len`, `sort_by`, `name`, `stamp`, `drop_names`**:
  só **flat**. Passados com entrada `#TCF1H` → **fail-loud** (nunca ignorados calados).
  - Uma coluna textual aceita `layers`, `min_len`, `stamp` e `name` (com
    `schema`). As opções de tabela `fallback`, `min_header`, `drop_names`,
    `parallel` e `sort_by` são recusadas quando saem do padrão.
  - Uma tabela com colunas nomeadas de comprimento zero mantém o marcador
    de vazio mesmo com `fallback=False`. O corpo literal vazio representaria
    uma linha com string vazia.
  - Registros retangulares usam a rota de tabela com o marcador R
    ([ADR-0049](../adr/0049-marcador-r-a-forma-da-entrada-e-metadado.md)).
    A ordem da lista faz parte do contrato, por isso `sort_by` é recusado.
    `name` só rotula uma coluna avulsa com `schema`.

### `stamp`: o header do single-col

`None` (default) e `True` → wire **com** `#TCF1\n`. **É o default em 100% dos casos**, mesmo
com conteúdo vazio ([ADR-0034](../adr/0034-header-default-100-porcento-single-col.md)): o
artefato se auto-explica em vez de depender de quem o produziu. Custa 6 B, e isso é aceito.

`stamp=False` → **escape explícito** (órfão, sem header). Só para (a) **transmissão**, onde o
contrato vive nas pontas, e (b) **container que já carrega o contrato** (ex.: parquet). Fora
disso, sair do default é erro.

O header é do **artefato**, não da coluna: o `#TCF1H` usa `encode` internamente como compressor
de coluna e passa `stamp=False`. Todo wire tem **exatamente 1** header.

Knobs detalhados por camada: [`encode-knobs.md`](encode-knobs.md).

## Índices de referência PRÉ-ALOCADOS (slot 0 = null)

A tabela de referências de uma coluna tem **duas metades**: os slots altos vêm do **dado**
(literais descobertos no encode) e os slots baixos vêm do **formato** (dicionário da versão,
que **não viaja no arquivo**). Essa segunda metade já existia: é o domínio `{false,true}` do
modo denso do bool. **null é outra entrada dela**, não um caso com regra própria.

| grafia | significado |
|---|---|
| `^0` | slot reservado 0 = `null` (forma explícita) |
| `0` | mesma coisa, grafia **otimizada** (a linha **inteira** igual a `0`) |
| `^1`, `^2`, … | 1º, 2º, … nó **declarado** (inalterado) |

**Incondicional e grátis**: `^N` sempre foi 1-based, então `^0` era espaço morto. Ocupá-lo não
tira endereço de nenhum dado (`^1` continua sendo o 1º nó declarado, byte-idêntico) e evita
que null consuma um endereço **vivo**. Como nada viaja no wire, a consistência entre encode e
decode é garantida por ser constante da **versão** do formato.

**Desambiguação posicional**: só a linha inteira igual a `0` é o especial. Um `0` dentro de
composição (`1~0`, `0..3`) continua sendo referência de **fragmento**, então "compor uma
string com null" permanece inexprimível na gramática.

**Rota flat aceita `list[str | None]`** (2026-07-25): uma coluna de string com nulls fica no
flat em vez de ser expulsa pro `#TCF1H`. Medido no lab `2026-07-25-1630`: **−36% mediano** em
colunas com null (pior caso −4%, melhor −58%), e **0%** (byte-idêntico) em colunas sem null.

`decode` de single-col pode devolver `list[str | None]`. Rota por tipo **inalterada**: o tipo é
preservado em todos os casos; o que muda é por onde: `[1, None]` sai `#TCF1n` e `[True, None]`
sai `#TCF1b` (**single-col tipado**, não `#TCF1H`), e `{"a": ["x", None]}` sai `#TCF1M`
(`#TCF1Ma`, multi-col flat). O null não puxa nenhuma dessas rotas para o hierárquico.

## kwargs de `decode`

- **`schema`**: reverse da pré-tx out-of-band (ADR-0015), mesmas formas do encode (incluindo a
  sobrecarga escalar em wire de UMA coluna; em 2+ o escalar é recusado ensinando); o header é
  autoritativo. O schema é **incremental**: só toca o que nomeia.
- **`max_length`** limita o número de elementos por coluna materializada. Vale para
  colunas simples, tabelas, registros e estruturas hierárquicas, inclusive colunas
  de controle. Em arrays aninhados, cada nível de um caminho conta os elementos
  de todas as linhas juntos. Duas listas de comprimento 2 no mesmo campo consomem
  quatro posições nesse nível.
- `None` usa o padrão de 10 milhões de elementos. Um inteiro positivo define o teto.
  Zero desativa a verificação. Negativos, booleanos, outros tipos e excesso de
  elementos geram `ValueError`. Uma entrada legítima também pode exceder o teto.
  A chamada falha sem entregar um resultado parcial.

  ```python
  from tcf import decode, encode

  rows = [{"id": 1}, {"id": 2}]
  assert decode(encode(rows), max_length=2) == rows
  ```

  A convenção de zero segue [zlib no Python](https://docs.python.org/3/library/zlib.html#zlib.Decompress.decompress),
  que limita bytes por chamada. O [RFC 8878 do Zstandard](https://www.rfc-editor.org/rfc/rfc8878.html#section-3.1.1.1.2)
  permite recusar janelas de memória excessivas. No TCF, o teto de elementos deixa
  de fora o tamanho das strings, o total de colunas e o consumo agregado de memória.
  Ao receber dados externos, limite também o tamanho da entrada e os recursos do processo.
  `view()` não recebe esse parâmetro.
