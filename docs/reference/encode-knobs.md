# Reference: knobs de `encode()`

Referência dos parâmetros opt-in de [`tcf.encode`](../../src/tcf/encoder.py). O uso sem argumentos
produz o formato **0.8** sem perdas (`#TCF.8M`, ou `#TCF.8R` se a entrada for lista de registros);
os parâmetros abaixo só mudam bytes/layout **quando passados explicitamente**.

<!-- doctest: skip -->
```python
from tcf import encode
encode(data, *, schema=None, side_outputs=None, parallel=False,
       layers=None, fallback=True, min_header=True, min_len=None, sort_by=None,
       name=None, stamp=None, drop_names=False)
```

Consulte a [matriz da API](api.md) para escolher opções compatíveis com a
forma de entrada. Uma coluna textual admite `layers` e `min_len`. Registros
retangulares usam a rota de tabela e preservam a ordem da lista.

## Esforço de busca

`layers=PipelineConfig(...)` controla o trabalho do encoder. O mesmo leitor
aceita os textos produzidos pelas combinações dessas opções.

| Opção com valor `False` | Trabalho dispensado | Trabalho que continua |
|---|---|---|
| `pre_pass` | Detecção de cadência e escolha automática do comprimento mínimo | OBAT usa `min_len` explícito ou 3. A análise de diagnóstico continua disponível em `SideOutputs`. |
| `obat_shape_preserve` | Tentativa de repetir a estrutura do valor anterior | Busca de prefixos e sufixos. Pode custar mais quando a dica evitaria a busca. |
| `hcc_seq_rle` | Busca de sequências com delta e periodicidade | Composição do HCC. IDs consecutivos podem ocupar mais espaço. |

As três opções começam ligadas. Desativá-las em conjunto mantém o OBAT e o HCC.
A opção de tabela `fallback=False` elimina também o candidato literal cru.
Avalie a política na ordem de entrada da aplicação, incluindo o custo da leitura.

## Knobs de bytes / layout

| knob | tipo | default | efeito | byte-impact |
|---|---|---|---|---|
| `fallback` | bool | `True` | por coluna escolhe `min(tcf, raw, dict, split)` | seleciona o corpo mais curto entre os candidatos elegíveis |
| `min_header` | bool | `True` | header mínimo (meta inline, tamanhos hex, última coluna sem size) | economiza bytes de header |
| `min_len` | int\|None | `None` (auto) | override do `min_len` do OBAT (afixos com `length < min_len` viram literal) | muda bytes só quando passado |
| `sort_by` | str\|None | `None` | **autoriza** reordenar as linhas pela coluna nomeada; o encoder emite as duas versões e fica com a menor | **zero-regressão** por construção (escolhe o menor), **order-free** |
| `drop_names` | bool | `False` | tira os nomes das colunas do header; a **ordem** passa a ser o contrato | economiza o header dos nomes (medido: 39 → 31 B em 2 colunas); o `decode` devolve `'0'`, `'1'`, ... |
| `stamp` | bool\|None | `None` | emite ou não a magic `#TCF.8` | só tem efeito em **single-col**: `False` tira a magic. Em multi-col a magic é estrutural e o knob não muda o wire |
| `name` | str\|None | `None` | rótulo do header em single-col **com** `schema` (`#TCF.8 nome:spec`) | soma o tamanho do rótulo; sem `schema` a chamada **levanta**, em vez de ignorar calado |

### `fallback` (default `True`)
O encoder calcula o corpo TCF e compara o tamanho com os candidatos
elegíveis, nesta ordem de desempate. Primeiro vem o literal cru (`!`), depois
o dicionário (`@`) e a divisão estrutural (`%`). Um empate preserva o candidato
já escolhido. O dicionário pode executar o núcleo no vocabulário e a divisão
pode abrir uma tabela de campos. Com `fallback=False`, permanece o corpo TCF,
ressalvado o marcador obrigatório das colunas de zero linhas.

### `min_header` (default `True`)
Header compacto: meta inline após `#TCF.8M`, tamanhos em hexadecimal e **última coluna sem `size`** (corpo até EOF).
- `min_header=False` → todas as colunas não-anônimas recebem tamanho no meta.

### `min_len` (int ≥ 1, ou `None`)
`None` (default) = auto por coluna (ADR-0010).
Um `int` aplica o **mesmo** `min_len` a **todas** as colunas (tuning manual; muda os bytes).
`min_len < 1` levanta `ValueError`.

### `sort_by` (str, ou `None`): O-FMT-02
**Autoriza** reordenar as linhas pela coluna-chave antes de encodar, agrupando os valores
iguais dela. Desde o [ADR-0050](../adr/0050-sort-by-vira-candidato-o-floor-decide.md) a
ordenação é um **candidato**, não uma ordem: o encoder encoda as duas versões e emite a
menor, do mesmo jeito que o `fallback` já escolhe entre modos por coluna.
- **Nunca-pior, e é por isso que ele não garante ordenar.** Um wire pedido com `sort_by` pode
  voltar na ordem de entrada, se ordenar não tiver ajudado. Quem precisa da tabela ordenada
  de fato ordena as linhas na origem, antes de encodar.
- **Faixa medida**: **−43,0%** quando as colunas companheiras são função da chave, e
  **+52,1%** quando são independentes dela (60 linhas, ADR-0050). O saldo vira negativo já na
  segunda companheira independente, porque a permutação agrupa os iguais da chave e desarruma
  todas as outras colunas de uma vez. É essa cauda que o candidato apara.
- **Order-free**: quando o encoder ordena, o `decode` devolve a ordem **ordenada**, e a
  original **não** é recuperável. Use só quando a ordem não importa, **nunca** numa
  transmissão que precise preservá-la.
- **A chave de ordenação é `str(valor)`**, lexicográfica: `'10'` vem antes de `'2'`, e um
  `None` compara como a string `'None'`. É deliberado, e não um bug em aberto: a ordenação
  aqui existe para agrupar iguais, e qualquer ordem total agrupa igualmente bem.
- **`ValueError`** se a coluna não existe, em `list[str]` (não há coluna nomeada para ordenar)
  e em `list[dict]` (ali a ordem da lista é a unidade que o chamador vê, e reordená-la calado
  seria o silêncio que o formato recusa).

```python
from tcf import encode, decode

ganha = {"k":      ["2", "10", "2", "10", "3", "2", "10", "3"],
         "nome":   ["beta", "alfa", "beta", "alfa", "gama", "beta", "alfa", "gama"],
         "cidade": ["Recife", "Natal", "Recife", "Natal", "Belem", "Recife", "Natal", "Belem"]}

len(encode(ganha)), len(encode(ganha, sort_by="k"))    # 104, 98: ordenar encolhe
decode(encode(ganha, sort_by="k"))["k"]                # ['10','10','10','2','2','2','3','3']

perde = dict(ganha, nome=["a", "b", "c", "d", "e", "f", "g", "h"],
                    cidade=["p", "q", "r", "s", "t", "u", "v", "w"])

len(encode(perde)), len(encode(perde, sort_by="k"))    # 77, 77: o encoder desistiu
decode(encode(perde, sort_by="k"))["k"]                # ['2','10','2','10','3','2','10','3']
```

As duas chamadas pedem a mesma coisa sobre a mesma chave. Na primeira as companheiras são
função de `k`, e ordenar paga; na segunda são todas distintas, ordenar só desarrumaria, e o
wire volta idêntico ao que sairia sem o kwarg.

O layout contíguo que a [`view()`](lazy-view.md) usa deixou de ser garantia deste knob. O
`agg_by` cai sozinho no caminho order-free e nunca levanta por causa disso; o `group_ranges`
continua estrito, porque ele é o inspetor de layout.

## Outras opções

| Opção | Efeito |
|---|---|
| `schema` | Aplica especificações declaradas e compara a representação resultante. Consulte [naturezas](../how-to/use-natures.md). |
| `parallel` | Distribui colunas entre processos e mantém a ordem de emissão. `False`, 0 e 1 usam o caminho serial. |
| `side_outputs` | Recebe características, registros de decisões e metadados da execução. |

## Ver também

- [ADR-0022](../adr/0022-v2a-fallback-identity-weld.md) (V2-A `!`), [ADR-0025](../adr/0025-v2b-dictionary-categorical-weld.md) (V2-B `@`), [ADR-0026](../adr/0026-structural-split-weld.md) (split `%`)
- [ADR-0023](../adr/0023-v2-minimal-header-weld.md) (header mínimo)
- [ADR-0049](../adr/0049-marcador-r-a-forma-da-entrada-e-metadado.md) (`#TCF.8R`, a forma da entrada como metadado), [ADR-0050](../adr/0050-sort-by-vira-candidato-o-floor-decide.md) (`sort_by` vira candidato)
- [docs/algorithms/TCF-format.md](../algorithms/TCF-format.md) (spec do formato)
- [how-to/inspect-compression.md](../how-to/inspect-compression.md)
