<!-- l10n: doc_id=obat · lang=en · canonical -->
**English** · [Português](OBAT.pt-BR.md)

# OBAT: Online Bidirectional Affix Tokenizer

OBAT finds reusable prefixes and suffixes in the distinct strings of a
column. The [encoder](../../src/tcf/encoder.py) supplies them in order of
first occurrence. Null has its own reserved slot. Repetitions remain in
the sequence passed to HCC, which chooses how to represent the tokens.

## How the search works

1. Emit the first string as a literal. Index each eligible string by
   its first and last three characters after processing it.
2. For each edge, search the corresponding bucket in insertion order.
   Keep the longest match that meets `min_len`. The first match wins a tie.
3. Skip a candidate if its length or the available space prevents it from
   beating the current best. Stop when a match fills the available space.
4. If the best prefix and suffix overlap, try keeping each one in turn
   and search again for the other within the remaining space. Choose
   greater coverage, then the longer prefix.
5. Emit the uncovered middle as a literal when present.

When the [cadence heuristic](../../src/tcf/auto_cadence.py) fires and
`obat_shape_preserve` is enabled, the [shape hint](../../src/tcf/obat_shape.py)
first tries to reuse the previous references and lengths. It may shorten
the edges to leave a literal middle. A failed hint resumes the indexed search.

## Tokens and reconstruction

| Token | Fragment reconstructed from a previously decoded string |
|---|---|
| `TokLit(text)` | The literal text |
| `TokRefPref(j, length)` | The first `length` characters of string `j` |
| `TokRefSuf(j, length)` | The last `length` characters of string `j` |

Concatenate the fragments in order. References point backwards, so
decoding terminates. For example, after `abc123xyz`, the string `abc456xyz`
can use a three-character prefix, the literal `456` and a three-character suffix.

## Cost and diagnostics

The [search](../../src/tcf/core/online.py) scans the matching buckets.
With many identical edges, a bucket can contain nearly every prior string.
For `U` distinct strings of length at most `L`, worst-case search costs
`O(U² L)`. The indices hold at most two entries per string.
Formatting the token log is optional via [SideOutputs](../reference/side-outputs.md).

## Connections

- [HCC](HCC.md): the layer that consumes OBAT's tokens
- [TCF-format](TCF-format.md): positioning of the format
