<!-- l10n: doc_id=obat · lang=pt-BR · source_lang=en · translation_of=OBAT.en.md · synced=2026-07-01 -->
[English](OBAT.en.md) · **Português**

> Tradução de [`OBAT.en.md`](OBAT.en.md). Se houver divergência, o original em inglês prevalece.
> A régua de atualização é o histórico do git.

# OBAT: Online Bidirectional Affix Tokenizer

O OBAT encontra prefixos e sufixos reutilizáveis nas strings distintas
de uma coluna. O [encoder](../../src/tcf/encoder.py) fornece os valores
na ordem da primeira ocorrência. Nulos têm posição reservada. A sequência
entregue ao HCC mantém as repetições, e o HCC escolhe como representar os tokens.

## Como funciona a busca

1. Emita a primeira string como literal. Depois de processar cada string
   elegível, indexe os três primeiros e os três últimos caracteres.
2. Para cada borda, percorra o grupo correspondente em ordem de inserção.
   Guarde o maior trecho que atinja `min_len`. Em empate vale a primeira ocorrência.
3. Pule o candidato se o comprimento dele ou o espaço disponível impedir
   que supere o melhor trecho. Encerre a busca ao preencher o espaço disponível.
4. Se o melhor prefixo e o melhor sufixo se sobrepuserem, tente conservar
   cada um deles e buscar o outro no espaço restante. Escolha a maior
   cobertura. Em empate, prefira o prefixo mais longo.
5. Emita o trecho central descoberto como literal, se houver.

Quando a [heurística de cadência](../../src/tcf/auto_cadence.py) dispara e
`obat_shape_preserve` está ativo, a [dica de forma](../../src/tcf/obat_shape.py)
tenta primeiro repetir as referências e os comprimentos anteriores. Pode
encurtar as bordas para deixar um trecho literal no meio. Se a tentativa
falhar, a busca recorre aos índices.

## Tokens e reconstrução

| Token | Trecho reconstruído |
|---|---|
| `TokLit(text)` | Texto literal |
| `TokRefPref(j, length)` | Primeiros `length` caracteres da string `j` |
| `TokRefSuf(j, length)` | Últimos `length` caracteres da string `j` |

Basta concatenar os trechos em ordem. As referências apontam para strings
anteriores, o que garante término. Depois de `abc123xyz`, por exemplo,
`abc456xyz` pode usar um prefixo de três caracteres, o literal `456` e
um sufixo de três caracteres.

## Custo e diagnóstico

A [busca](../../src/tcf/core/online.py) percorre os grupos de bordas
correspondentes. Quando as bordas se repetem muito, quase todas as strings
anteriores podem cair no mesmo grupo. Para `U` strings distintas de tamanho
máximo `L`, o pior caso da busca custa `O(U² L)`. Os índices guardam no
máximo duas entradas por string. A formatação do log de tokens é opcional
via [SideOutputs](../reference/side-outputs.md).

## Conexões

- [HCC](HCC.md): camada que consome os tokens de OBAT
- [TCF-format](TCF-format.md): posicionamento do formato
