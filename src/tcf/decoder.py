"""Leitura do texto TCF com seleção da rota pelo cabeçalho."""

from __future__ import annotations

import warnings

from tcf.composicional.hcc_seqrle import HCCSeqRLE

from tcf.composicional.syntax import check_max_length, resolve_max_length
from tcf.wire import DISC_RECORDS, MAGIC_BASE, MAGIC_HIER_STR, check_signature


def _avisa_schema_ignorado(per_col, colunas: list, usadas: set, *, where: str) -> None:
    """Avisa quando um `schema=` do decode não teve como ser usado.

    O header é AUTORITATIVO: quem decide se uma nature foi aplicada é o `:id` que o encoder
    escreveu, e o `schema=` do decode só serve para resolver um id que o registry core não
    conhece (ADR-0041). A consequência é que uma declaração pode não encostar em nada, e até
    2026-08-31 isso acontecia **calado**: `decode(w, schema={'zzz': 'cpf'})` sobre um wire
    `:ip` devolvia a tabela intacta sem uma palavra, enquanto a MESMA declaração no encode é
    erro duro (`T-NATURE-IGNORADA-CALADA`).

    Aqui é warning e não erro, de propósito: a decisão registrada em 2026-07-17 manteve a
    tolerância do decode, e o fato novo é só a medição do silêncio, não um dano.

    E avisa de UM caso só: a chave **não nomeia coluna nenhuma** do wire. Chave que nomeia
    uma coluna sem `:id` fica calada de propósito, porque ali o silêncio é a resposta certa:
    coluna sem `:id` é definitivamente original (pós-FLOOR), não aplicar é o comportamento
    deliberado que impediu uma corrupção silenciosa em 2026-07-12, e passar o spec
    defensivamente sem saber quais colunas mantiveram a nature é uso legítimo. Avisar ali
    dispararia em resposta correta, que é a receita para a pessoa aprender a filtrar os avisos
    do TCF e perder o canal para o que importa.
    """
    if not per_col:
        return
    nomes = set(colunas)
    posicoes = range(len(colunas))
    orfas = [
        c
        for c in per_col
        if (c not in posicoes if isinstance(c, int) else c not in nomes)
    ]
    if not orfas:
        return
    warnings.warn(
        f"{where}: {sorted(map(str, orfas))} não nomeia(m) coluna deste wire "
        f"(colunas: {colunas}), então a declaração foi ignorada. O header é autoritativo: "
        f"o `schema=` do decode só resolve id fora do registry core.",
        UserWarning,
        stacklevel=3,
    )


def _resolve_header_spec(nature_id: str, supplied, *, where: str):
    """Resolve um ID do header pelo registry core ou por spec declarado fora dele.

    A comparacao e' contra o WIRE_ID (plano do DADO, ADR-0041), ESTRITA: id
    historico (`:data-iso` dos wires pre-rename) nao resolve — le-se out-of-band
    com `dataclasses.replace(SPEC, wire_id=<id do header>)` (ADR-0024: o passado
    se le pelo git, nao por bagagem no codigo)."""
    from tcf.natures import _resolve_nature_id

    spec = _resolve_nature_id(nature_id)
    if spec is not None:
        return spec
    if supplied is not None and getattr(supplied, "wire_id", None) == nature_id:
        return supplied
    if supplied is not None:
        raise ValueError(
            f"nature-id {nature_id!r} no header {where} nao coincide com o wire_id "
            f"do spec out-of-band ({getattr(supplied, 'wire_id', None)!r}, "
            f"name={getattr(supplied, 'name', None)!r})"
        )
    raise ValueError(
        f"nature-id desconhecido no header {where}: {nature_id!r} — registry core "
        "fechado; forneca o spec out-of-band via schema= (wire historico: "
        "schema=dataclasses.replace(SPEC, wire_id=<id do header>))"
    )


def decode(
    tcf_text: str,
    *,
    schema=None,
    max_length: int | None = None,
) -> list | dict | str | int | float | bool | None:
    """Reconstrói a entrada conforme o cabeçalho do texto TCF.

    schema complementa as transformações identificadas no cabeçalho.
    max_length limita os elementos materializados por coluna, inclusive
    colunas de controle e níveis de arrays. None usa o teto padrão.
    Zero desativa o teto. Exceder o limite gera ValueError.
    """
    if not isinstance(tcf_text, str):
        # BUG-10d (lote 3): fronteira clara em vez de AttributeError fundo.
        raise TypeError(
            f"decode espera str (conteudo TCF em texto); got {type(tcf_text).__name__}"
        )
    max_length = resolve_max_length(max_length)
    nature = None
    nature_per_col = None
    if schema is not None:
        from tcf.natures import resolve_schema

        _kind, _resolved = resolve_schema(schema, where="decode(schema=)")
        if _kind == "single":
            nature = _resolved
        else:
            nature_per_col = _resolved
    line1 = tcf_text.split("\n", 1)[0]
    stamped = check_signature(line1)
    if stamped and len(line1) == len(tcf_text):
        if line1.startswith(MAGIC_HIER_STR):
            from tcf.hierarchical import HierarchicalError

            raise HierarchicalError("cabecalho sem LF")
        raise ValueError("cabecalho sem LF")
    # Só a coluna avulsa pode declarar polaridade. A pontuação final de
    # nomes em metadados M, R e H pertence ao nome.
    suffix = line1[len(MAGIC_BASE) :] if stamped else ""
    if stamped and suffix[:1] not in ("M", "H", DISC_RECORDS):
        _tag, _sufixo = _separa_sufixo_polaridade(suffix)
        if _sufixo:
            from tcf.composicional.polaridade import despolariza

            _corpo = tcf_text[len(line1) + 1 :]
            line1 = MAGIC_BASE + _tag
            tcf_text = line1 + "\n" + despolariza(_corpo, _sufixo)
    # Discriminador #TCF1 (ADR-0029): char logo apos '#TCF1'. 'M'=multi (#TCF1M),
    # ' '=single+spec (#TCF1 ...), ''=version-stamp (line1 == '#TCF1').
    disc = line1[len(MAGIC_BASE) : len(MAGIC_BASE) + 1] if stamped else None
    # HIER: #TCF1H (disc 'H', ADR-0031) — codec hierarquico (weld T-CODE-TCF8H-WELD).
    # Camada L2 aditiva: dispatch O(1) pelo char; L1 (compressor de coluna) reusado.
    if disc == "H":
        from tcf.hierarchical import decode_hierarchical

        return decode_hierarchical(tcf_text, max_length=max_length)
    # TIPADO: #TCF1<tag> (tag in {b,n,s}) — single-col TIPADO (weld #4). Pre-avaliador de
    # apelidos (camada implicita): expande o header tipado -> forma explicita
    # e delega o CORPO ao core (_decode_column), castando pro tipo. A variavel `modo` (o conceito
    # do '~') e' DEDUZIDA DA POSICAO (indice 6); NAO ha '~' no wire. #4a = modo CORE; denso bN = #4b.
    if disc in _TAGS_TIPO:
        # `nature` chega ate' a rota tipada (weld EXP-018): antes ela nem recebia o
        # parametro, entao um spec out-of-band era ignorado CALADO aqui.
        return _decode_typed(tcf_text, disc, max_length=max_length, nature=nature)
    # bN DE DOMINIO: #TCF1B<w><n> (dominio primeiro) / #TCF1C<w><n> (dominio por ultimo).
    # Densidade por CARDINALIDADE — ver composicional/dominio_bn.py e ADR-0036.
    if disc in _DISCS_BN:
        from tcf.composicional.dominio_bn import decode_bn

        return decode_bn(tcf_text, disc, _decode_column, max_length=max_length)
    # FAIL-LOUD (ADR-0032 §6): discriminador reservado/desconhecido apos '#TCF1' NAO
    # pode degradar pra decode orfao silencioso (corrompe).
    if disc is not None and disc not in ("M", DISC_RECORDS, " ", ""):
        raise ValueError(f"#TCF1: discriminador {disc!r} desconhecido — nao decodavel.")

    # MULTI: #TCF1M (disc 'M', meta inline) e REGISTROS: #TCF1R (disc 'R', ADR-0049).
    # O `R` tem o MESMO corpo e o MESMO meta do multi: ele so' registra que a entrada veio
    # como `list[dict]`, entao o caminho e' um so' e a remontagem acontece no fim.
    if disc in ("M", DISC_RECORDS):
        from tcf.multi import _decode_multi_impl

        if disc == DISC_RECORDS:
            # O parser multi confere o proprio magic, e ele exige `#TCF1M` com razao: ele
            # decodifica MULTI. A forma de origem e' assunto desta camada, entao a troca do
            # discriminador se desfaz aqui, e o `multi/core.py` segue sem saber do `R`.
            tcf_text = MAGIC_BASE + "M" + tcf_text[len(MAGIC_BASE) + 1 :]
        result, header_ids, casts_adiados = _decode_multi_impl(
            tcf_text, max_length=max_length
        )

        def _aplica_casts_adiados():
            """Cast das colunas que tem NATURE e TIPO, DEPOIS de desfeita a nature.

            O corpo dessas colunas guarda a grafia transformada (`01` num int com spec de
            padding). Castar antes de desfazer a nature le' isso como numero e levanta,
            que era o wire morto da onda 1 (2026-08-27).
            """
            if not casts_adiados:
                return
            from tcf.hierarchical import _dec_scalar

            for _col, _tipo in casts_adiados.items():
                result[_col] = [
                    None if v is None or v == "" else _dec_scalar(v, _tipo)
                    for v in result[_col]
                ]

        # SOBRECARGA escalar, simetrica ao encode: wire multi
        # de UMA coluna aceita schema="id"/objeto. Em 2+ colunas o escalar era
        # aceito e SILENCIOSAMENTE nao usado (a classe calada que este projeto
        # cacha) — agora fail-loud ensinante.
        if nature is not None:
            if len(result) == 1:
                nature_per_col = {next(iter(result)): nature}
                nature = None
            else:
                raise ValueError(
                    f"decode(schema=): forma escalar num wire multi de "
                    f"{len(result)} colunas ({list(result)}) — use "
                    f"schema={{coluna: spec}}; o escalar vale quando o wire tem "
                    f"UMA coluna"
                )
        # Natures auto-descritas no header (#TCF1M e' SELF-DESCRIBING): o header e'
        # AUTORITATIVO — resolve+aplica os :id. Pos-FLOOR (T-SPEC-DEEPDIVE §5.1), uma
        # coluna SEM :id significa DEFINITIVAMENTE valores ORIGINAIS (a nature perdeu
        # o min() ou nao foi passada). Logo o `nature_per_col` out-of-band do decode
        # NAO deve tocar colunas nao-marcadas — fazia isso e CORROMPIA silenciosamente
        # valores que casassem a forma base-94 (achado da verificacao adversarial do
        # FLOOR, 2026-07-12). Para IDs fora do registry core, o spec out-of-band so'
        # entra se o WIRE_ID coincidir exatamente com o ID do header (ADR-0041).
        header_resolved: set[str] = set()
        if header_ids:
            # nome -> posicao, pro schema= com chave int (a ordem das colunas do
            # wire e' a ordem de `result`; so' materializa se houver chave int).
            _pos_of = (
                {n: i for i, n in enumerate(result)}
                if nature_per_col and any(isinstance(k, int) for k in nature_per_col)
                else {}
            )
            for name, nat_id in header_ids.items():
                supplied = nature_per_col.get(name) if nature_per_col else None
                if supplied is None and _pos_of:
                    supplied = nature_per_col.get(_pos_of[name])
                spec = _resolve_header_spec(
                    nat_id, supplied, where=f"multi-col coluna {name!r}"
                )
                # Wrapper de modulo, nao o metodo: e' ele que trata o slot nulo do core
                # (`None` volta `None`). Ver `natures/templated_checked.py::decode_value`.
                from tcf.natures import decode_value as _nat_de

                result[name] = [_nat_de(spec, v) for v in result[name]]
                header_resolved.add(name)
        # Colunas sem :id continuam definitivamente originais; o parâmetro
        # out-of-band não pode inferir uma nature perdida pelo FLOOR.
        _avisa_schema_ignorado(
            nature_per_col,
            list(result),
            header_resolved,
            where="decode(schema=) multi-col",
        )
        _aplica_casts_adiados()
        if disc == DISC_RECORDS:
            # REMONTA a forma de origem (ADR-0049). O wire guarda colunas; a entrada era
            # uma lista de dicionarios, e e' nela que o `decode` devolve. As colunas do
            # `#TCF1R` sao retangulares por construcao (a canonizacao so' aceita tabela), e a
            # ORDEM das chaves e' a de emissao, que e' a da entrada.
            _nomes = list(result)
            _n = len(result[_nomes[0]]) if _nomes else 0
            return [{k: result[k][i] for k in _nomes} for i in range(_n)]
        return result

    # SINGLE + SPEC: '#TCF1 [nome]:spec' (disc espaco). Retorna LIST.
    if disc == " ":
        meta = line1[len(MAGIC_BASE) + 1 :]  # apos "#TCF1 "
        body = tcf_text[len(line1) + 1 :]  # apos a 1a '\n'
        _name, _, nat_id = meta.partition(":")  # nome opcional, descartado
        values = _decode_column(body, max_length=max_length)
        spec = _resolve_header_spec(nat_id, nature, where="single-col")
        # Wrapper de modulo (trata `None` = slot nulo do core), nao o metodo cru.
        from tcf.natures import decode_value as _nat_de

        return [_nat_de(spec, v) for v in values]  # header vence

    # SINGLE version-stamp: line1 == '#TCF1' (disc vazio). Carimbo de versao
    # (magic-number p/ file/libmagic, ADR-0029) — body single-col puro segue.
    # Out-of-band `nature=` NAO aplicado: pos-FLOOR (T-SPEC-DEEPDIVE §5.1) uma nature
    # que VENCE emite '#TCF1 :id' (self-describing); stamp/orfao = valores ORIGINAIS
    # (a nature perdeu OU nao foi passada). Aplicar o spec aqui corromperia originais
    # que casassem a forma base-94 (mesma classe do achado multi-col; o schema= escalar
    # existe pro cross-check do ':id'; #TCF1 e' self-describing e manda).
    if disc == "":
        body = tcf_text[len(line1) + 1 :]  # apos "#TCF1\n"
        if body == "":
            # '#TCF1\n' (corpo vazio) = [] — canonicidade do vazio (owner,
            # simetrico ao encode). Distinto de '#TCF1\n\n' (corpo '\n' -> ['']) e do
            # orfao. O version-stamp SEMPRE tem corpo nao-vazio, entao nao colide.
            return []
        return _decode_column(body, max_length=max_length)

    # ORFAO: single-col body puro (sem shebang) — camada 1 (ADR-0029).
    return _decode_column(tcf_text, max_length=max_length)


def _decode_column(tcf_text: str, max_length: int | None = None) -> "list[str | None]":
    """Lê o corpo textual de uma coluna com o limite do chamador."""
    syn = HCCSeqRLE()
    return syn.decode(tcf_text, max_length=max_length)


# --- SINGLE-COL TIPADO (weld #4) — pre-avaliador: header tipado -> forma explicita -> core ---
# Camada 2 (SIGNIFICADO): tag -> tipo, char de modo -> largura. O '~' NAO esta' aqui (nunca e' byte).
# ATUALIZADO 2026-08-16 (auditoria docs x codigo): o comentario antigo dizia "Hoje: bool; 'n'/'s'
# RESERVADOS, NAO decodaveis". Isso venceu — as TRES tags decodam:
#   'b' -> bool, modos b1 (denso 1 bit) / b2 (ternario, ADR-0037) / bB (lazytype, ADR-0039)
#   'n' -> numero (int/float)
#   's' -> string EXPLICITA — decoda, mas o encoder NAO emite (usa a forma implicita sem tag);
#          e' a assimetria deliberada da tabela de tags em docs/reference/api.md.
# O que sobra fora dessas tres cai no fail-loud 'discriminador desconhecido'.
def _separa_sufixo_polaridade(resto: str) -> "tuple[str, str]":
    """`'#TCF1<resto>'` -> `(tag, sufixo_de_polaridade)`. `('', '')` quando nao ha' sufixo.

    O sufixo e' 1-2 chars IGUAIS de pontuacao no fim; a tag e' o prefixo alfanumerico. A
    separacao e' inequivoca por construcao: a FAIXA do delimitador exclui digito e letra, e
    nenhum discriminador de hoje (`M`, `H`, `b`, `n`, `s`, espaco, vazio) e' pontuacao.

    Conservador de proposito — so' separa quando o resto inteiro casa `[alnum]*[pont]{1,2}`.
    `'#TCF1 nome:id'` tem espaco e `:`, nao casa, e segue pro caminho de spec intocado.
    """
    from tcf.composicional.polaridade import FAIXA

    faixa = frozenset(FAIXA)
    i = len(resto)
    while i > 0 and resto[i - 1] in faixa:
        i -= 1
    sufixo = resto[i:]
    if not sufixo or len(sufixo) > 2 or any(c != sufixo[0] for c in sufixo):
        return "", ""
    tag = resto[:i]
    if not tag.isalnum() and tag != "":
        return "", ""
    return tag, sufixo


#: Discriminadores do bN de dominio (ADR-0036). `B` = dominio primeiro (streaming);
#: `C` = dominio por ultimo (lote). Ver `composicional/dominio_bn.py`.
_DISCS_BN = frozenset({"B", "C"})

_TAGS_TIPO = frozenset({"b", "n", "s"})
_LARGURA_MODO = {
    "1": 1,
    "2": 2,
    "4": 4,
    "8": 8,
}  # modo denso bN (larguras); subtipos = preparado


def _cast_tipo(strs: "list[str | None]", tag: str) -> list:
    """Camada explicita->tipo: os literais do core viram o tipo TIPADO (a semantica nao some).

    `None` (slot 0 pre-alocado) ATRAVESSA qualquer tag: null nao pertence a um tipo, ele e'
    a ausencia do valor. Casta-se so' o que e' literal.

    Tag `b` — DUAS grafias, uma emitida: **slots** `"1"`/`"2"` (canonica, UNICA emitida desde
    o weld 2026-08-01, ADR-0038) e **nomes** `"false"`/`"true"` (decodavel-NAO-emitido:
    wires legados + futuro opt-in legivel; mesmo contrato do modo `C` da ADR-0036).
    O resto e' fail-loud. FONTE UNICA da tabela: `tcf/tipos_internos.py` (CAST_B).
    """
    if tag == "b":
        from tcf.tipos_internos import CAST_B

        for s in strs:
            if s is not None and s not in CAST_B:
                raise ValueError(
                    f"#TCF1b: valor fora do dominio bool (slots 1/2): {s!r}"
                )
        return [None if s is None else CAST_B[s] for s in strs]
    if tag == "n":
        from math import isfinite

        out = []
        for s in strs:
            if s is None:
                out.append(None)
                continue
            try:
                v = int(s)
            except ValueError:
                try:
                    v = float(s)
                except ValueError:
                    raise ValueError(
                        f"#TCF1n: valor fora do dominio numerico: {s!r}"
                    ) from None
                if not isfinite(v):
                    # NaN/±Inf ficam FORA do JSON (RFC 8259) e o encoder nunca os emite —
                    # aceitar aqui seria assimetria (decode entendendo o que encode recusa).
                    raise ValueError(
                        f"#TCF1n: NaN/Infinity nao e' JSON (RFC 8259): {s!r}"
                    )
            # CANONICIDADE POR RE-EMISSAO. O encoder grafa
            # com `str` (o `render` do `_tipo_single_col`); entao a grafia canonica de `v` e'
            # `str(v)`, e qualquer outra e' um wire que o encoder nunca produziria.
            #
            # Sem esta linha, CINCO familias de grafia colidiam no mesmo valor — medido:
            #   '01'->1  '1.50'->1.5  '+1'->1  '1e3'->1000.0  '1_0'->10   (PEP 515!)
            # E' a MESMA classe do bug de cabecalho que a auditoria de 2026-07-28 pegou no
            # bN, e o `test_grafia_nao_canonica_fail_loud` ja' travava o invariante para o
            # HEADER enquanto o VALOR ficava aberto. O invariante existia e nao era aplicado.
            #
            # Mora aqui, no `_cast_tipo`, porque este e' o ponto unico das DUAS rotas
            # numericas do SINGLE-COL TIPADO (corpo core `#TCF1n` e denso bN `#TCF1nB`).
            # Gate numa so' criaria a divergencia entre irmaos que ja' custou 4 bugs.
            #
            # ATENCAO — sao TRES rotas numericas no formato, nao duas (auditoria;
            # a redacao anterior deste comentario dizia "as duas" e induzia o leitor a achar
            # que a familia estava fechada). A terceira e' o `#TCF1H`, que tem cast proprio
            # em `hierarchical.py::_dec_scalar` (ramo `n`, via `json.loads`) e NAO passa por
            # aqui — e' por onde vai todo numero multi-coluna/aninhado. Ela aceita grafia
            # nao-canonica (`1e3`, `1.50`, `0e0`, `-0`) em silencio.
            # Nivel E5/E4 pela escala de verificacao (so' alcancavel por wire escrito a mao,
            # nunca por `encode`->`decode`), portanto REGISTRADO e nao corrigido aqui:
            # ver `notas/2026-08/2026-08-07-triagem-auditoria-nB-pela-escala.md` achado [1].
            if str(v) != s:
                raise ValueError(
                    f"#TCF1n: grafia numerica nao-canonica {s!r} (canonica: {str(v)!r}) "
                    f"— duas grafias para o mesmo valor violariam a canonicidade do wire"
                )
            out.append(v)
        return out
    return list(strs)  # 's' = string (identidade)


def _decode_typed(
    tcf_text: str, tag: str, max_length: int | None = None, nature=None
) -> list:
    """Decode do single-col tipado. A variavel `modo` (o '~' conceitual) e' deduzida da POSICAO.

    Contratos de retorno: modo core/denso -> lista do TIPO da tag (`b` -> bool/None);
    lazy `#TCF1bB` (ADR-0039) -> lista mista [bool | None | str] (contrato UNIAO —
    ver `_decode_lazy_bool`)."""
    line1, _sep, body = tcf_text.partition("\n")
    resto = line1[len(MAGIC_BASE) + 1 :]  # apos '#TCF1<tag>' (tag = 1 char, indice 5)
    # LAZY BOOL #TCF1bB (ADR-0039): resto = 'B<w><n-hex>' — dominio de extras + bits.
    # Uniao bool+str(+null) com tipo preservado; decode DEDICADO (_decode_lazy_bool).
    # n/s com 'B' caem no fail-loud de header denso abaixo (lazy numerico = outro ticket).
    if resto[:1] == "B" and tag == "b":
        return _decode_lazy_bool(tcf_text, max_length=max_length)
    # DENSO bN TIPADO `#TCF1nB<w><n>`. A coluna numerica de
    # baixa cardinalidade nao tinha NENHUMA faceta de bits: `int 0/1` x200 gastava 608 B onde
    # 55 bastam. O bloqueio registrado na ADR-0036 era "exige tag DENTRO do cabecalho, que e'
    # grafia nova" — nao e': o `#TCF1bB` (lazy bool, ADR-0039) ja' usa esta forma exata
    # (tag no indice 5, modo no 6, depois `<w><n>`). O que muda e' so' o CAST na volta.
    #
    # Reescreve o cabecalho pra forma explicita e DELEGA ao `decode_bn` — mesmo idioma que a
    # rota tipada ja' usa pro corpo core (expande o apelido, delega, casta). Delegar em vez de
    # duplicar o parser e' o que faz o `nB` herdar de graca TODAS as checagens do bN:
    # canonicidade do header, marcador obrigatorio, nada depois dos bits, todo slot
    # referenciado, e as tres validacoes do payload b64.
    if resto[:1] == "B" and tag == "n":
        from tcf.composicional.dominio_bn import decode_bn

        return _cast_tipo(
            decode_bn(
                MAGIC_BASE + tcf_text[len(MAGIC_BASE) + 1 :],
                "B",
                _decode_column,
                max_length=max_length,
                rotulo=f"{MAGIC_BASE}{tag}B",
            ),
            tag,
        )
    # SPEC NA ROTA TIPADA (weld EXP-018): `#TCF1<tag> [nome]:id`. O disc do indice 6 e'
    # ESPACO, como no single-col de string — a tag e' que ocupa o 5. O spec e' revertido
    # ANTES do `_cast_tipo`: ele opera sobre a GRAFIA (o que o `render` produziu), e o cast
    # so' entao devolve o tipo. Inverter a ordem daria `int('_lixo')`.
    if resto[:1] == " ":
        _nome, _, nat_id = resto[1:].partition(":")
        strs = _decode_column(body, max_length=max_length) if body else []
        spec = _resolve_header_spec(nat_id, nature, where=f"single-col tipado {tag!r}")
        from tcf.natures import decode_value as _nat_de

        return _cast_tipo([_nat_de(spec, s) for s in strs], tag)
    # A VARIAVEL DE DECISAO: resto vazio -> modo CORE (implicito); senao -> modo DENSO bN.
    if resto == "":
        strs = _decode_column(body, max_length=max_length) if body else []
        return _cast_tipo(strs, tag)
    # MODO DENSO bN (weld #4b): resto = '<modo><n>'. modo = 1 char (largura); n = HEX (owner
    # 2026-07-24: len(hex(n))<=len(dec(n)) p/ todo n>=0, nunca pior, O(1)). Parse posicional: modo
    # sempre 1o char, entao hex nao colide com o namespace do <modo>.
    modo_c, nhex = resto[:1], resto[1:]
    n = None
    if modo_c in _LARGURA_MODO and nhex:
        try:
            n = int(nhex, 16)
        except ValueError:
            n = None
        # CANONICIDADE (evita '0a'/'a' colidirem no mesmo valor — mesma classe do weld #2/LF):
        # a grafia hex precisa ser a MINIMA (sem zero a esquerda, minusculo); re-formata e compara.
        if n is not None and f"{n:x}" != nhex:
            n = None
    if n is None:
        raise ValueError(
            f"#TCF1{tag}: header de modo denso invalido: {resto!r} (esperado <modo><n-hex>)"
        )
    check_max_length(n, max_length)
    return _decode_denso(body, tag, _LARGURA_MODO[modo_c], n)


def _decode_denso(b64: str, tag: str, w: int, n: int) -> list:
    """Modo denso: base64 -> bit-unpack a w bits -> indices -> tipo (dominio implicito).

    Dominio implicito CONGELADO: w=1 (b1) -> false=0/true=1; w=2 (b2 ternario, weld
    2026-07-31, ADR-0037) -> null=0/false=1/true=2, simbolo 3 = RESERVADO (fail-loud).
    FONTE UNICA das tabelas: `tcf/tipos_internos.py` (TABELA_B1/TABELA_B2).

    FAIL-LOUD por integridade (verif. adversarial wf_85fcea32, alinhado a ADR-0032 §6 e ao
    cross-check byte-exato do #TCF1H): base64 ESTRITO + payload de tamanho EXATO. Wire adulterado
    (n != payload, char fora do alfabeto, padding lixo) para alto — nunca corrompe em silencio.
    """
    from tcf.bitpack import unpack_w

    if tag != "b":
        # n/s densos exigiriam dominio EMBUTIDO (nao implicito) — fora do escopo #4b (namespace reservado).
        raise ValueError(
            f"#TCF1{tag}: modo denso so' implementado p/ bool; n/s exigem dominio embutido"
        )
    if w not in (1, 2):  # b1 = bool puro; b2 = ternario. Outra largura = invalido
        raise ValueError(
            f"#TCF1b: largura denso invalida w={w} p/ bool (esperado 1 ou 2)"
        )
    # FONTE UNICA: este ramo fazia as checagens INLINE e serviu de
    # modelo pro `valida_payload_b64`. Deixar duplicado e' o que causou o problema original —
    # o denso evoluiu, o bN e o lazy nao, e a divergencia so' apareceu por auditoria. Agora as
    # tres rotas chamam a mesma funcao; quem melhorar a regra melhora as tres.
    # `padded=True`: o denso emite base64 COM `=` (as outras duas emitem sem).
    from tcf.composicional.dominio_bn import valida_payload_b64

    raw = valida_payload_b64(b64, n, w, "#TCF1b", padded=True)
    idx = unpack_w(raw, w, n)
    # Dominio implicito CONGELADO — FONTE UNICA: `tcf/tipos_internos.py` (TABELA_B1/B2).
    from tcf.tipos_internos import TABELA_B1, TABELA_B2

    if w == 1:
        return [TABELA_B1[i] for i in idx]
    # b2 TERNARIO: indice fora da tabela (3 = RESERVADO) -> fail-loud (wire adulterado)
    if any(i >= len(TABELA_B2) for i in idx):
        raise ValueError(
            "#TCF1b: simbolo 3 fora do dominio ternario do denso b2 (wire adulterado)"
        )
    return [TABELA_B2[i] for i in idx]


def _decode_lazy_bool(tcf_text: str, max_length: int | None = None) -> list:
    """Lazy bool `#TCF1bB<w><n>` (ADR-0039): uniao bool+str(+null) com tipo preservado.

    Cabeca CONGELADA implicita null=0/false=1/true=2 (TABELA_B2 de `tcf/tipos_internos.py`)
    + extras str declarados no arquivo a partir do slot 3 — a mecanica do `decode_bn`
    (ADR-0036) com a cabeca bool implicita. Contrato UNIAO: devolve lista mista
    `[bool | None | str]`. NAO reusa `decode_bn` de proposito: ele mapearia indice->dominio
    declarado escondendo a distincao cabeca/extra — e um pos-mapeamento `"true"->True`
    fundiria o EXTRA `"true"` com o `True` da cabeca (a armadilha de tipos, lab 0322).

    FAIL-LOUD (espelho do `decode_bn` + o check da fiacao 2026-08-01-0322): header hex
    MINIMO canonico, marcador `=` ausente, conteudo apos o bloco de bits, dominio
    REDECLARANDO a cabeca (`0` cru le como None = slot 0 — a cabeca 0/1/2 e' implicita e
    NUNCA se declara), tabela maior que 2^w, indice fora da tabela, payload nao-base64.
    """
    from tcf.bitpack import unpack_w
    from tcf.composicional.dominio_bn import BS, MARCADOR, MAX_W, _le_grafia
    from tcf.tipos_internos import TABELA_B2

    line1, _sep, resto = tcf_text.partition("\n")
    campos = line1[len(MAGIC_BASE) + 2 :]  # apos '#TCF1bB'
    if len(campos) < 2 or campos[0] not in "12345678":
        raise ValueError(
            f"#TCF1bB: cabecalho nao-canonico: largura {campos[:1]!r} fora de 1..{MAX_W}"
        )
    w = int(campos[0])
    nhex = campos[1:]
    if any(c not in "0123456789abcdef" for c in nhex):
        raise ValueError(f"#TCF1bB: contagem nao-hexadecimal-canonica: {nhex!r}")
    n = int(nhex, 16)
    if f"{n:x}" != nhex:  # grafia MINIMA: sem zero a esquerda
        raise ValueError(f"#TCF1bB: contagem nao-canonica: {nhex!r} (canonico: {n:x})")
    check_max_length(n, max_length)
    linhas = resto.split("\n")
    alvo = next((j for j, ln in enumerate(linhas) if ln.startswith(MARCADOR)), None)
    if alvo is None:
        raise ValueError(
            f"#TCF1bB: wire sem o marcador {MARCADOR!r} — corpo nao-canonico"
        )
    if any(ln for ln in linhas[alvo + 1 :]):
        raise ValueError("#TCF1bB: conteudo apos o bloco de bits — corpo nao-canonico")
    b64 = linhas[alvo][1:]
    bloco = "\n".join(
        ln[1:] if ln.startswith(BS + MARCADOR) else ln for ln in linhas[:alvo]
    )
    # `_decode_column` ja' devolve o `0` cru como None (slot 0) — None aqui = cabeca
    # redeclarada. Dominio de linha VAZIA e' VALIDO: e' o extra "" (string vazia);
    # `_decode_column("\n")` devolve [""] — espelho do bugfix `[:-1]` do dominio_bn.
    decod = _decode_column(bloco + "\n", max_length=max_length)
    if not decod:
        raise ValueError("#TCF1bB: dominio lazy vazio — corpo nao-canonico")
    if any(s is None for s in decod):
        raise ValueError(
            "#TCF1bB: dominio redeclara a cabeca congelada (slot 0 = null) — grafia "
            "nao-canonica; a cabeca 0/1/2 e' implicita e NUNCA se declara"
        )
    extras = [_le_grafia(s) for s in decod]
    tabela = list(TABELA_B2) + extras
    if len(tabela) > (1 << w):
        raise ValueError(
            f"#TCF1bB: tabela lazy com {len(tabela)} valores nao cabe em {w} bits"
        )
    # FONTE UNICA de validacao de payload: o
    # `validate=True` sozinho NAO pega extensao com bytes ZERO — `payload + "AAAA"` era
    # aceito CALADO aqui. Faltavam a re-codificacao (grafia canonica) e o tamanho exato,
    # que o `_decode_denso` ja' fazia. As tres sao independentes.
    from tcf.composicional.dominio_bn import valida_payload_b64

    raw = valida_payload_b64(b64, n, w, "#TCF1bB")
    saida = []
    for i in unpack_w(raw, w, n):
        if i >= len(tabela):
            raise ValueError(
                f"#TCF1bB: indice {i} fora da tabela lazy de {len(tabela)} valores "
                f"— corpo nao-canonico"
            )
        saida.append(tabela[i])
    return saida
