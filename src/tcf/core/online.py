"""OBAT — Online Bidirectional Affix Tokenizer.

Os índices por trigrama restringem a busca de prefixos e sufixos às
strings anteriores com a mesma borda (ADR-0009). A ordem de inserção
preserva o desempate pela primeira ocorrência.
"""

from dataclasses import dataclass


@dataclass
class TokLit:
    text: str

    def __repr__(self) -> str:
        return f"L({self.text!r})"


@dataclass
class TokRefPref:
    string_id: int
    length: int

    def __repr__(self) -> str:
        return f"P({self.string_id},{self.length})"


@dataclass
class TokRefSuf:
    string_id: int
    length: int

    def __repr__(self) -> str:
        return f"S({self.string_id},{self.length})"


Token = TokLit | TokRefPref | TokRefSuf


def lcp_len(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def lcs_len(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[len(a) - 1 - i] == b[len(b) - 1 - i]:
        i += 1
    return i


# Em grupos de bordas iguais, o limite de comprimento permite pular
# candidatos e parar ao atingir o teto. O teste estrito preserva o menor id
# em empates, inclusive quando a busca termina antes de percorrer o grupo.
def _melhor_pref(s, ls, strings, lens, prefix_index, max_len, min_len):
    """Hash-indexed: busca so' candidatos com mesmo trigrama inicial.
    Bucket ordenado por ordem de insercao = id ascendente, preserva
    tie-break.
    """
    if ls < min_len or max_len < min_len:
        return 0, 0
    bucket = prefix_index.get(s[:3])
    if not bucket:
        return 0, 0
    best_id, best_len = 0, 0
    teto = ls if ls < max_len else max_len
    for idx in bucket:
        lb = lens[idx]
        n = ls if ls < lb else lb
        if max_len < n:
            n = max_len
        if n <= best_len:
            continue
        b = strings[idx]
        i = 0
        while i < n and s[i] == b[i]:
            i += 1
        if i >= min_len and i > best_len:
            best_len, best_id = i, idx + 1
            if best_len == teto:
                break
    return best_id, best_len


def _melhor_suf(s, ls, strings, lens, suffix_index, max_len, min_len):
    if ls < min_len or max_len < min_len:
        return 0, 0
    bucket = suffix_index.get(s[-3:])
    if not bucket:
        return 0, 0
    best_id, best_len = 0, 0
    teto = ls if ls < max_len else max_len
    s_back = ls - 1
    for idx in bucket:
        lb = lens[idx]
        n = ls if ls < lb else lb
        if max_len < n:
            n = max_len
        if n <= best_len:
            continue
        b = strings[idx]
        b_back = lb - 1
        i = 0
        while i < n and s[s_back - i] == b[b_back - i]:
            i += 1
        if i >= min_len and i > best_len:
            best_len, best_id = i, idx + 1
            if best_len == teto:
                break
    return best_id, best_len


def _escolher_par(s, ls, strings, lens, prefix_index, suffix_index, min_len):
    """Escolhe (pref_id, pref_len, suf_id, suf_len) maximizando
    cobertura sem overlap.

    Caminho rapido: melhor pref + melhor suf, se couberem sem overlap.
    Caso contrario: 2 candidatos.

    Empate favorece o prefixo mais longo.
    """
    bp_id, bp_len = _melhor_pref(s, ls, strings, lens, prefix_index, ls, min_len)
    bs_id, bs_len = _melhor_suf(s, ls, strings, lens, suffix_index, ls, min_len)

    if bp_len + bs_len <= ls:
        return bp_id, bp_len, bs_id, bs_len

    # Overlap. Gera 2 candidatos.
    novo_suf_id, novo_suf_len = _melhor_suf(
        s, ls, strings, lens, suffix_index, ls - bp_len, min_len
    )
    cand_a = (bp_id, bp_len, novo_suf_id, novo_suf_len)

    novo_pref_id, novo_pref_len = _melhor_pref(
        s, ls, strings, lens, prefix_index, ls - bs_len, min_len
    )
    cand_b = (novo_pref_id, novo_pref_len, bs_id, bs_len)

    if cand_a[1] + cand_a[3] > cand_b[1] + cand_b[3]:
        return cand_a
    if cand_b[1] + cand_b[3] > cand_a[1] + cand_a[3]:
        return cand_b
    if cand_a[1] >= cand_b[1]:
        return cand_a
    return cand_b


def processar(
    strings_unicas: list[str], min_len: int = 3, *, coletar_log: bool = False
) -> tuple[list[list[Token]], str | None]:
    log = [f"min_len = {min_len}", ""] if coletar_log else None
    tokens_por_string: list[list[Token]] = []
    lens = [len(s) for s in strings_unicas]
    prefix_index: dict[str, list[int]] = {}
    suffix_index: dict[str, list[int]] = {}

    for idx, s in enumerate(strings_unicas):
        ls = lens[idx]
        if log is not None:
            log.append(f"--- string {idx + 1}: {s!r} (len={ls}) ---")

        if idx == 0:
            tokens_por_string.append([TokLit(s)])
            if log is not None:
                log.append("  primeira string -> literal puro")
                log.append("")
            if ls >= min_len:
                prefix_index.setdefault(s[:3], []).append(idx)
                suffix_index.setdefault(s[-3:], []).append(idx)
            continue

        bp_id, bp_len, bs_id, bs_len = _escolher_par(
            s, ls, strings_unicas, lens, prefix_index, suffix_index, min_len
        )

        if log is not None:
            log.append(f"  pref: len={bp_len} de string {bp_id}")
            log.append(f"  suf:  len={bs_len} de string {bs_id}")
            log.append(f"  cobertura: {bp_len + bs_len} de {ls}")

        tokens: list[Token] = []
        if bp_len > 0:
            tokens.append(TokRefPref(bp_id, bp_len))
        meio = s[bp_len : ls - bs_len]
        if meio:
            tokens.append(TokLit(meio))
        if bs_len > 0:
            tokens.append(TokRefSuf(bs_id, bs_len))

        tokens_por_string.append(tokens)
        if log is not None:
            log.append(f"  tokens: [{' + '.join(repr(t) for t in tokens)}]")
            log.append("")

        if ls >= min_len:
            prefix_index.setdefault(s[:3], []).append(idx)
            suffix_index.setdefault(s[-3:], []).append(idx)

    return tokens_por_string, "\n".join(log) if log is not None else None
