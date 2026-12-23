"""Codificação de uma coluna, tabela, registros ou dados hierárquicos.

Por coluna, a análise opcional orienta o OBAT na escolha de afixos.
O HCC codifica as composições e pode agrupar sequências.
"""

from __future__ import annotations

from tcf.auto_cadence import detect_cadence_from_features
from tcf.auto_min_len import detect_min_len_from_features
from tcf.column_features import analyze_column
from tcf.composicional.hcc_seqrle import HCCSeqRLE
from tcf.composicional.syntax import M8AVirtualRefsSyntax
from tcf.core.online import processar
from tcf.obat_shape import processar_with_hint
from tcf.pipeline import DEFAULT_PIPELINE, PipelineConfig
from tcf.side_outputs import SideOutputs


def _nature_apply_stats(spec, statuses: list[str]) -> dict:
    """Telemetria (byte-neutra) do encode_value de uma nature: apply-rate por
    coluna. Conta quantos valores comprimiram ('compressible') vs cairam em
    fallback literal, com o breakdown por razao (taxonomia Kim 2003). NAO afeta
    os bytes — alimenta SideOutputs.nature_apply (efeito colateral zero-custo)."""
    from collections import Counter

    by_status = Counter(statuses)
    total = len(statuses)
    compressible = by_status.get("compressible", 0)
    return {
        "spec": getattr(spec, "name", repr(spec)),
        "total": total,
        "compressible": compressible,
        "apply_rate": (compressible / total) if total else 0.0,
        "by_status": dict(by_status),
    }


# (T-QA-8 lote 3) O antigo guard `_reject_linebreaks` foi absorvido: cada ramo
# valida \n/\r FUNDIDO na passada de stringificacao (_to_str) — ramo dict em
# `_encode_multi` (BUG-06), ramo list inline abaixo (BUG-10a). Valida-se o que
# VAI SER USADO (pos-transformacao), em 1 passada. Contrato lossless
# (T-CODE-RT-EDGES bug 2): LF delimita 1 valor por linha; \n embutido
# corromperia o round-trip EM SILENCIO — fail-loud na fronteira.


# --- DISPATCH type-coherent (Passo 2, API unica: encode/decode sao a porta do dev) ---
def _lista_flat(data) -> bool:
    """list single-col FLAT: nao-vazia e todos `str` OU `None`. Lista vazia/tipada/de-dict -> .8H.

    `None` entra no flat desde a pre-alocacao do slot 0: null e' mais um valor da
    coluna, referenciado como `0`. Antes, uma unica ocorrencia expulsava a coluna inteira pro
    envelope `.8H` — que compra generalidade (aninhamento, tipos mistos) que uma coluna de
    string com nulls nao usa. Ganho medido no lab 2026-07-24-2210.
    """
    return (
        isinstance(data, list)
        and bool(data)
        and all(x is None or isinstance(x, str) for x in data)
    )


def _tipo_single_col(data):
    """`(tag, render)` se `data` e' uma coluna single-col TIPADA; senao `None`.

    FONTE UNICA da deteccao de tipo do single-col. Antes so' o bool tinha ramo;
    generalizado p/ que cada tipo novo seja uma LINHA aqui, nao um bloco novo no `encode`.

    - `None` NAO define o tipo: ele mora no slot 0 pre-alocado e convive com qualquer tag.
      Coluna so'-null nao e' tipada -> cai no flat de string (que ja' materializa o slot).
    - `bool` ANTES de int: em Python `bool <: int`, entao a ordem e' load-bearing.
    - float nao-finito (NaN/±Inf) NAO entra: fica fora do JSON (RFC 8259) e o `.8H` ja'
      fail-loud. Deixar entrar aqui aceitaria calado o que o formato recusa.
    - Uniao bool+str(+null) NAO e' tipo unico -> `None` aqui. Quem a captura e' a rota
      LAZY BOOL `#TCF.8bB` (ADR-0039), dispensada no `encode` antes do `.8H`.
    """
    if not isinstance(data, list) or not data:
        return None
    vals = [x for x in data if x is not None]
    if not vals:
        return None
    if all(type(x) is bool for x in vals):
        # RENDER EM SLOTS CONGELADOS (ADR-0038): o core grafava `true`/`false`
        # como NOMES; agora grafa o INDICE — FONTE UNICA da tabela: `tcf/tipos_internos.py`
        # (RENDER_B; mesma tabela do denso b2, ADR-0037). Nomes seguem DECODAVEIS
        # (decodavel-nao-emitido; precedente: modo `C` da ADR-0036).
        from tcf.tipos_internos import RENDER_B

        return "b", lambda v: RENDER_B[v]
    if all(type(x) is int or type(x) is float for x in vals):
        from math import isfinite

        if any(type(x) is float and not isfinite(x) for x in vals):
            return None  # NaN/±Inf -> .8H -> fail-loud
        return "n", str
    return None


def _registros_flat(data):
    """`list[dict]` RETANGULAR e PLANA -> as colunas dela; qualquer outra coisa -> `None`.

    A forma da entrada e' METADADO, nao rota (ADR-0049): `[{v: d}, {v: d}]` e `{v: [d, d]}`
    sao a mesma tabela e devem comprimir igual. Sem esta canonizacao a lista de dicionarios
    caia no `.8H`, que emite so' a rota `tcf`, sem o `min(tcf, raw, dict, split)` do `.8M`.
    Medido: ate' +430% na mesma coluna, so' por causa da grafia.

    Recusa (e deixa seguir pro `.8H`, que e' a rota certa pra elas) tudo que nao e' tabela:
    ragged, aninhado, array na celula, chave nao-str e lista vazia. A recusa e' uma passada
    so', e as varreduras que ela faz sao as mesmas que o encoder faria depois.

    Recusa TAMBEM quem tem `\\n` ou `\\r` em nome ou valor, e isso NAO e' detalhe: o `.8H`
    escapa folhas e nomes, o `.8M` os recusa (o wire e' LF-only e o LF separa o meta). Sem
    esta guarda o roteamento TIRARIA uma capacidade que a entrada ja' tinha, trocando um
    round-trip que funciona por um `ValueError`, que e' a pior classe de regressao.
    """
    if not (isinstance(data, list) and data):
        return None
    if not all(type(r) is dict for r in data):
        return None
    chaves = list(data[0])
    if not chaves or not all(isinstance(k, str) for k in chaves):
        return None
    if any("\n" in k or "\r" in k for k in chaves):
        return None  # nome com quebra -> .8H escapa
    # Mesmas chaves NA MESMA ORDEM: a ordem das colunas do wire e' a de entrada, e um
    # dicionario com as chaves trocadas de lugar descreveria outra tabela.
    if any(list(r) != chaves for r in data[1:]):
        return None
    for r in data:
        for v in r.values():
            if isinstance(v, (dict, list)):
                return None  # aninhado -> .8H
            if isinstance(v, str) and ("\n" in v or "\r" in v):
                return None  # folha com quebra -> .8H escapa
    return {k: [r[k] for r in data] for k in chaves}


def _tabela_flat(data) -> bool:
    """dict multi-col FLAT: nao-vazio, todos os valores sao list[str] de MESMO tamanho
    (tabela retangular). dict com valor escalar/aninhado, colunas tipadas ou ragged -> .8H.
    Precedencia flat (parecer 2340 §2): dict[str,list[str]] retangular preserva compat/bytes."""
    if not (isinstance(data, dict) and data):
        return False
    if not all(isinstance(k, str) for k in data):
        # chave nao-str -> .8H -> HierarchicalError tipado (D_json), por construcao;
        # antes caia num TypeError cru dentro do meta do .8M
        return False
    vals = list(data.values())
    if not all(isinstance(v, list) for v in vals):
        return False
    tamanhos = {len(v) for v in vals}
    if len(tamanhos) != 1:  # ragged -> .8H
        return False
    # ZERO linhas fica no `.8M` (2026-08-26). Antes caia no `.8H` porque o corpo de uma
    # coluna vazia colidia com o de UMA linha vazia: os dois eram 0 byte, e nao havia de
    # onde deduzir a diferenca. O slot `@` (V2-B) desfaz a colisao sem tocar o formato,
    # porque o row-count dele sai de `len(stream) // width`, e nao de contar `\n`: stream
    # vazio e' zero, sem ambiguidade. Medido: `{"v": []}` cai de 18 B (.8H) pra 12 B, e
    # some a anomalia de tirar a ultima linha e o wire CRESCER. Ver
    # `experiments/lab/dirty/2026-08/2026-08-26/2026-08-26-0400-uma-coluna-e-o-vazio/`.
    # Coluna TIPADA (int/float/bool) e `None` NAO tiram mais a tabela do `.8M`: o tipo
    # viaja como tag de 1 byte no meta (`!8N=valor`), e o nulo pelo slot 0 do core. Antes
    # bastava um int pra tabela inteira cair no `.8H`, que nao roda o
    # `min(tcf,raw,dict,split)`: medido, +43,6% de bytes no adult-census. O `.8H` continua
    # dono do que E' aninhado: dict/list dentro da celula e ragged. O 0-linha
    # RETANGULAR saiu dessa lista em 2026-08-26 (ver o comentario acima).
    if not all(
        x is None or isinstance(x, (str, int, float, bool)) for v in vals for x in v
    ):
        return False
    # HOMOGENEIDADE POR COLUNA, com o MESMO juiz do `.8H` (2026-08-27, onda 0).
    #
    # O `.8M` decidia o tipo da coluna pela PRIMEIRA celula e nunca conferia o resto. Numa
    # coluna mista isso nao dava erro: dava dado errado. Medido em 300 pares de tipos, 30
    # perdas CALADAS (`[1,""]` volta `[1,None]`, `["a",1]` volta `["a","1"]`, `[1,"1"]`
    # volta `[1,1]`) e 18 wires que o proprio `decode` nao le'. E a ORDEM das celulas
    # decidia qual dos dois danos acontecia.
    #
    # As outras duas familias ja' recusavam esse dado: o single-col por `_tipo_single_col`
    # (que tambem devolve None e deixa o `.8H` levantar) e o `.8H` por `_scalar_type`. A
    # correcao aqui e' so' PARAR DE REIVINDICAR a tabela: quem levanta continua sendo o
    # `.8H`, com a mesma mensagem que ele ja' dava, entao as tres portas passam a recusar o
    # mesmo conjunto pela mesma frase, por construcao e nao por coincidencia.
    #
    # `_scalar_type` tambem carrega o teste de finitude, o que fecha `NaN`/`Infinity`: eles
    # ficam fora do JSON (RFC 8259), o single e o `.8H` ja' recusavam, e o `.8M` gravava
    # `#TCF.8M!3N=c\nnan`, um wire morto.
    from tcf.hierarchical import HierarchicalError, _scalar_type

    for v in vals:
        try:
            _scalar_type([x for x in v if x is not None])
        except HierarchicalError:
            return False  # -> .8H -> fail-loud com a frase dele
    return True


# kwargs SO'-flat (default) -> em rota .8H, se != default = fail-loud (nunca ignorar calado,
# parecer 2340 §2.4). `side_outputs` e `nature_per_col` VALEM no .8H e nao entram aqui.
_KWARGS_FLAT_DEFAULT = {
    "parallel": False,
    "nature": None,
    "layers": None,
    "fallback": True,
    "min_header": True,
    "min_len": None,
    "sort_by": None,
    "name": None,
    "stamp": None,
    "drop_names": False,
}


def _rejeita_kwargs_flat_no_8h(**kw) -> None:
    ruins = [k for k, v in kw.items() if v != _KWARGS_FLAT_DEFAULT[k]]
    if ruins:
        # `nature` e' o canal INTERNO do schema escalar — pro usuario, a grafia e' schema=
        ruins = ["schema (forma escalar)" if k == "nature" else k for k in ruins]
        raise ValueError(
            f"kwargs {ruins} so' valem no flat de STRING (single/multi-col); nao se aplicam a "
            f"esta entrada (hierarquica .8H, tipada #TCF.8<tag> ou vazia). Use "
            f"schema={{path: spec}} p/ specs no .8H, ou reformate a entrada."
        )


def _encode_lazy_bool(data, side: SideOutputs | None = None) -> "str | None":
    """Candidato lazy bool `#TCF.8bB<w><n>` (ADR-0039) ou `None` quando nao se oferece.

    Uniao {bool, str, None} com >=1 bool E >=1 str: hoje essa coluna cai no `.8H` e
    FAIL-LOUD (uniao de tipos nao e' hierarquizavel) — o lazy e' o UNICO candidato que
    preserva o tipo, entao emite o wire direto, SEM min() (fiacao do lab
    2026-08-01-0322, sem bloqueadores).

    Cabeca CONGELADA implicita null=0/false=1/true=2 (TABELA_B2 de `tcf/tipos_internos.py`)
    + extras str declarados no arquivo a partir do slot 3, por 1a aparicao — a mecanica do
    `dominio_bn` (ADR-0036) com a cabeca bool implicita. Dominio comprimido pelo proprio
    core (mesma disciplina: `_grafa`, `[:-1]` da linha vazia final, escape `\\=` de linha
    comecando com `=`), b64 sem padding, n em hex minimo. Lab de origem:
    2026-08-01-0229-lazytype-bool-extras.

    NAO se oferece (devolve `None` -> cai no `.8H`, que fail-loud na uniao):
    - extra com LF embutido (achado da fiacao 0322: `_encode_column(['a\\nb'])` devolve
      CALADO — o fail-loud de LF mora no encode flat publico, nao no `_encode_column`;
      um extra com LF corromperia o parse do dominio. Check EXPLICITO aqui);
    - w > 8 (extras > 253) — teto do namespace bN (MAX_W do `dominio_bn`).
    """
    if not isinstance(data, list) or not data:
        return None
    tipos = {type(x) for x in data}
    if not tipos <= {bool, str, type(None)} or not {bool, str} <= tipos:
        return None
    extras: list[str] = []
    vistos: set[str] = set()
    for x in data:
        if type(x) is str and x not in vistos:
            vistos.add(x)
            extras.append(x)
    # QUEBRA DE LINHA no extra: o wire e' LF-only (AGENTS §wire, output-convention), e o
    # dominio do `bB` grava o extra LITERAL, uma linha por valor. O check era so' de LF, e
    # o CR passava: `encode([True, "a\rb"])` gravava o byte 0d cru no wire, com round-trip
    # exato mas fora da convencao canonica. As rotas irmas ja' recusavam CR (single e
    # multi) ou o escapavam (`.8H`); esta era a unica porta aberta.
    if any("\n" in e or "\r" in e for e in extras):
        return None
    import base64

    from tcf.bitpack import pack_w
    from tcf.composicional.dominio_bn import BS, MARCADOR, MAX_W, _grafa
    from tcf.multi.core import MAGIC_SINGLE_V3
    from tcf.tipos_internos import TABELA_B2

    w = (3 + len(extras) - 1).bit_length()  # ceil(log2(3 + k)), k >= 1 -> w >= 2
    if w > MAX_W:
        return None
    idx = {v: i for i, v in enumerate(TABELA_B2)}  # None:0, False:1, True:2
    ex_idx = {e: 3 + i for i, e in enumerate(extras)}
    # `type(x) is str` separa extra da cabeca — evita a colisao de dict "1" vs True.
    packed = pack_w([ex_idx[x] if type(x) is str else idx[x] for x in data], w)
    b64 = base64.b64encode(packed).decode("ascii").rstrip("=")
    _bl = _encode_column([_grafa(e) for e in extras], header="val", side=side)
    bloco = _bl[:-1] if _bl.endswith("\n") else _bl
    escapado = "\n".join(
        BS + ln if ln.startswith(MARCADOR) else ln for ln in bloco.split("\n")
    )
    magic = MAGIC_SINGLE_V3.decode("utf-8")
    return f"{magic}bB{w}{len(data):x}\n{escapado}\n{MARCADOR}{b64}"


def encode(
    data,
    *,
    schema=None,
    side_outputs: SideOutputs | None = None,
    parallel: bool | int = False,
    layers: PipelineConfig | None = None,
    fallback: bool = True,
    min_header: bool = True,
    min_len: int | None = None,
    sort_by: str | None = None,
    name: str | None = None,
    stamp: bool | None = None,
    drop_names: bool = False,
) -> str:
    """Codifica uma coluna, tabela, registros ou estrutura aninhada em texto TCF.

    A forma de data determina a rota e as opções aceitas. schema indica
    transformações reversíveis e side_outputs recebe diagnósticos opcionais.
    layers configura o pré-processamento, a dica do OBAT e o seq-RLE do HCC.
    min_len define o comprimento mínimo dos afixos.

    Para tabelas, parallel controla o trabalho por coluna, fallback habilita
    a disputa de representações e min_header abrevia os tamanhos no cabeçalho.
    sort_by permite reordenar as linhas se houver economia. drop_names troca
    os nomes originais por posições na leitura.

    Em coluna textual, stamp=False permite omitir o carimbo. Uma transformação
    que precise se identificar mantém o cabeçalho. name rotula a coluna com
    schema escalar. Consulte docs/reference/api.md e docs/reference/encode-knobs.md.
    """
    if layers is not None and not isinstance(layers, PipelineConfig):
        raise TypeError(
            f"layers deve ser PipelineConfig (ou None); got {type(layers).__name__}"
        )
    if not isinstance(parallel, (bool, int)):
        raise TypeError(f"parallel deve ser bool ou int; got {type(parallel).__name__}")
    if not isinstance(parallel, bool) and parallel < 0:
        raise ValueError(
            f"parallel deve ser >= 0 (0/False=serial; 1=serial deduzido; "
            f"N>=2 = N workers); got {parallel}"
        )
    # Em schema, uma chave inteira indica posição. A string "0" é um nome.
    nature = None
    nature_per_col = None
    _alvo_e_tabela = False  # schema escalar apontado a uma tabela de 2+ colunas
    if schema is not None:
        from tcf.natures import resolve_schema

        _kind, _resolved = resolve_schema(schema, where="encode(schema=)")
        if _kind == "single":
            # A tabela ALVO da sobrecarga, seja qual for a grafia. Uma lista de registros
            # retangular e' tabela do mesmo jeito que o dict de colunas (ADR-0049), e antes
            # de 2026-09-01 ela caia no `else` abaixo e o spec era DESCARTADO CALADO: a
            # mesma chamada levantava como dict e passava em branco como registros.
            _tabela_alvo = data if isinstance(data, dict) else _registros_flat(data)
            if _tabela_alvo is not None and len(_tabela_alvo) == 1:
                # SOBRECARGA: alvo INEQUIVOCO — tabela de UMA
                # coluna aceita a forma escalar, sem cerimonia de dict. Com 2+
                # colunas o escalar segue erro ensinante (qual coluna? informacao
                # genuinamente necessaria).
                nature_per_col = {next(iter(_tabela_alvo)): _resolved}
            else:
                nature = _resolved
                _alvo_e_tabela = _tabela_alvo is not None
        elif isinstance(data, dict):
            _cols = list(data)
            _out: dict = {}
            for _k, _spec in _resolved.items():
                if isinstance(_k, int):
                    if not 0 <= _k < len(_cols):
                        raise ValueError(
                            f"encode(schema=): posicao {_k} fora do range — a "
                            f"tabela tem {len(_cols)} coluna(s) ({_cols})"
                        )
                    _k = _cols[_k]
                if _k in _out:
                    raise ValueError(
                        f"encode(schema=): coluna {_k!r} recebeu spec DUAS vezes "
                        f"(posicao e nome apontando pra mesma coluna?)"
                    )
                _out[_k] = _spec
            nature_per_col = _out
        else:
            if any(isinstance(_k, int) for _k in _resolved):
                raise ValueError(
                    "encode(schema=): chave int (posicao) so' vale pra tabela "
                    "dict — dataset .8H enderessa por PATH (str); single-col "
                    "usa schema='id' (escalar)"
                )
            nature_per_col = _resolved
    if nature is not None and _alvo_e_tabela:
        raise ValueError(
            "schema escalar ('id'/objeto) aplica a single-col (list) ou tabela "
            "de UMA coluna; com 2+ colunas use schema={coluna: spec}, porque qual "
            "coluna e' informacao necessaria (T-QA-8 BUG-10g). Vale igual para dict "
            "de colunas e para lista de registros: as duas sao a mesma tabela."
        )
    if (
        isinstance(data, list)
        and nature_per_col
        and not any(isinstance(x, (dict, list)) for x in data)
    ):
        # `nature_per_col` precisa de colunas COM NOME, e uma lista de ESCALARES nao tem
        # nenhuma — vale pra flat all-str (BUG-10g), pra TIPADA (`[1,2,3]`) e pra vazia.
        # `list[dict]` (dataset .8H) ACEITA `{path: spec}`: e' a rota de nature
        # hierarquica e ela aplica de verdade (medido 799 -> 52 B). `list[list]` cai no
        # .8H, que ja' explica melhor ("nao e' folha ESCALAR do dataset") — por isso o
        # `any(dict|list)` deixa os dois passarem.
        # ANTES o cheque era `_lista_flat(data)`, FALSO pra lista tipada -> o spec era
        # aceito e DESCARTADO CALADO.
        raise ValueError(
            "schema={coluna: spec} aplica a multi-col (dict) ou dataset (list[dict], .8H); "
            f"esta entrada e' uma lista de escalares (len={len(data)}) — pra single-col "
            "use schema='id' escalar (T-QA-8 BUG-10g / T-NATURE-IGNORADA-CALADA)"
        )
    if name is not None and (isinstance(data, dict) or nature is None):
        raise ValueError(
            "name= so' tem efeito em single-col COM schema escalar (rotulo do header "
            "'#TCF.8 nome:spec'); sem isso seria ignorado calado (T-QA-8 BUG-10e)"
        )
    if nature is not None or nature_per_col:
        # EMISSAO fail-loud do wire_id (ADR-0041): grafia + anti-mascarada,
        # validadas NA PORTA, antes de qualquer dispatch — a rota .8H envolve a
        # emissao interna num try/except que cai pro piso, e validar la' dentro
        # ENGOLIRIA o spec hostil em vez de recusar alto. Aqui cobre
        # single/multi/.8H de uma vez.
        from tcf.natures import _valida_emissao

        if nature is not None:
            _valida_emissao(nature, where="schema=")
        for _col, _sp in (nature_per_col or {}).items():
            if _sp is None:
                continue  # slot None = coluna sem nature (contrato pre-existente)
            _valida_emissao(_sp, where=f"nature_per_col[{_col!r}]")
    cfg = layers if layers is not None else DEFAULT_PIPELINE
    if min_len is not None and min_len < 1:
        raise ValueError(f"min_len deve ser >= 1 (ou None pra auto); got {min_len}")
    if _lista_flat(data):
        # SINGLE-COL FLAT (list, nao-vazia, TODOS str). Lista vazia (BUG-03 resolvido: `[]`
        # agora e' representavel via .8H `#D0`), lista tipada (`[1,2,3]` -> array .8H) e
        # list[dict] caem na ROTA .8H abaixo (dispatch type-coherent, Passo 2).
        # `_stringify_checked` valida \n/\r (BUG-06); a conversao e' no-op aqui (all-str).
        from tcf.multi.core import _stringify_checked, MAGIC_SINGLE_V3

        if sort_by is not None:
            # Ate' 2026-09-01 esta rota IGNORAVA o `sort_by`, calada, e o silencio estava
            # pinado em teste. As outras quatro rotas o recusam alto. O buraco existia
            # porque uma lista de uma coluna nao tem coluna NOMEADA pra ordenar, e ignorar
            # parecia inofensivo: nao e'. Quem passou o kwarg pediu uma coisa e recebeu
            # outra, sem sinal, que e' a classe de falha que este formato mais combate.
            raise ValueError(
                f"sort_by={sort_by!r} nao vale em lista de uma coluna: nao ha' coluna "
                f"nomeada pra ordenar. Ordene a lista voce mesmo (`sorted(...)`), ou passe "
                f"a tabela como dict de colunas se ela tiver mais de uma."
            )
        # O resto da lista, fechado no mesmo movimento (cauda do `.8`). Os quatro sao
        # declarados "(multi-col)" na propria docstring do `encode`, e medido: nao mexem
        # UM BYTE em nenhum de seis corpora nesta rota. Aceita-los calado era o ultimo
        # buraco da regra "nunca ignorar calado", e nem era decisao: a rota `.8H`, a
        # tipada e a vazia ja' os recusavam, com esta mesma mensagem.
        #
        # O `min_len` NAO entra aqui, e a distincao e' o ponto: ele nao se diz multi-col e
        # de fato FUNCIONA no single-col (medido, 46 B -> 23 B numa coluna de IDs e
        # 363 B -> 56 B em unicos longos). Recusa-lo seria tirar uma capacidade real.
        _so_multi = {
            "parallel": parallel,
            "fallback": fallback,
            "min_header": min_header,
            "drop_names": drop_names,
        }
        _passados = [k for k, v in _so_multi.items() if v != _KWARGS_FLAT_DEFAULT[k]]
        if _passados:
            # As grafias vem do registro da era (`tcf.wire`), nao de literal: a catraca
            # de `test_wire_eras.py` existe exatamente pra isso, e pegou esta mensagem.
            from tcf.wire import MAGIC_MULTI, MAGIC_RECORDS

            raise ValueError(
                f"kwargs {_passados} so' valem em tabela de VARIAS colunas "
                f"(`{MAGIC_MULTI}`/`{MAGIC_RECORDS}`): eles escolhem candidato POR "
                f"COLUNA, escrevem o meta por "
                f"coluna, omitem NOMES de coluna ou paralelizam ENTRE colunas, e uma "
                f"lista de uma coluna nao tem nada disso. Passe a tabela como dict de "
                f"colunas, ou tire o kwarg. O `min_len` vale aqui e continua valendo."
            )
        data = _stringify_checked(data)
        magic = MAGIC_SINGLE_V3.decode("utf-8")  # "#TCF.8"
        if nature is not None:
            # FLOOR single-col: a nature
            # COMPETE — encoda o original (órfão) e a nature-transformada
            # (`#TCF.8 [nome]:id` header), fica a MENOR (incluindo o custo do
            # header self-describing). So' vence se cobrir esse custo. Se perde ->
            # órfão/stamp, SEM marcador (o arquivo deixa de se auto-explicar; o
            # trade self-explain-vs-compete e a deducao de spec vao pro .9, §6).
            if name is not None and (":" in name or "\n" in name):
                raise ValueError(
                    f"name de single-col nao pode conter ':' nem '\\n' "
                    f"(reservado pro meta #TCF.8): {name!r}"
                )
            from tcf.natures.templated_checked import encode_value

            pairs = [encode_value(nature, v) for v in data]
            transformed = [p for p, _ in pairs]
            body_orig = _encode_column(data, header="val", cfg=cfg, min_len=min_len)
            body_nat = _encode_column(
                transformed, header="val", cfg=cfg, min_len=min_len
            )
            # `:id` = wire_id CURTO (plano do DADO, ADR-0041) — nunca o `name`.
            # O comprimento decide o FLOOR: com `:data-iso` (10 B) a nature
            # perdia em N>=11 diarias; com `:dt` vence (12 flips medidos).
            header_nat = f"{magic} {name or ''}:{nature.wire_id}\n"
            # FLOOR: compara os blobs completos; empate fica no baseline.
            # o baseline compete na MESMA grafia que sera' emitida (com header por default)
            # — inclusive POLARIZADA. Comparar contra a grafia antiga daria
            # vitoria a' nature em disputa que ela perde de fato.
            if stamp is False:
                baseline = body_orig
            else:
                from tcf.composicional.polaridade import polariza

                _suf_b, _body_b = polariza(body_orig)
                baseline = f"{magic}{_suf_b}\n{_body_b}"
                # O BASELINE TEM DE SER O QUE O ENCODER EMITIRIA DE FATO (weld
                # T-DATA-LAZY-ISO, 2026-08-08). Ate' aqui o FLOOR da nature comparava so'
                # contra o corpo do CORE — mas o bN de dominio (ADR-0036) tambem e'
                # candidato na rota flat, e ele costuma vencer justo nas colunas de baixa
                # cardinalidade que atraem nature. Medido antes desta linha: coluna de 2
                # CPFs repetidos saia com 61 B sem `nature=` (rota bN) e 198 B com — a
                # nature "vencia" um baseline que o encoder nao emitiria.
                #
                # E' a MESMA classe do que era o `T-BN-TIPADO`: o candidato existe e a rota
                # nao o consultava. Comparar contra o baseline errado nao e' so' perder
                # bytes — e' o FLOOR deixando de ser nunca-pior, que e' a invariante que
                # sustenta todo mecanismo novo do projeto.
                from tcf.composicional.dominio_bn import candidatos as _bn_cands

                for _c in _bn_cands(
                    data, lambda vs: _encode_column(vs, header="val", cfg=cfg), None
                )[:1]:  # so' o modo `B`, como na rota flat
                    if len(_c.encode("utf-8")) < len(baseline.encode("utf-8")):
                        baseline = _c
            candidate = header_nat + body_nat
            win = len(candidate.encode("utf-8")) < len(baseline.encode("utf-8"))
            if side_outputs is not None:
                stats = _nature_apply_stats(nature, [s for _, s in pairs])
                stats["used"] = win
                side_outputs.nature_apply = {"val": stats}
                _encode_column(
                    transformed if win else data,
                    header="val",
                    side=side_outputs,
                    cfg=cfg,
                    min_len=min_len,
                )
            if win:
                return header_nat + body_nat
            body = body_orig  # nature perdeu -> órfão/stamp abaixo
        else:
            body = _encode_column(
                data, header="val", side=side_outputs, cfg=cfg, min_len=min_len
            )
        if stamp is False:
            # ESCAPE EXPLICITO: single-col orfao, sem `#TCF.8`. So' por
            # pedido — casos de transmissao e de embutir em container que ja' carrega o
            # contrato (parquet), onde o header nao paga. O contrato passa a viver nas
            # pontas: quem produz e quem consome combinam fora do arquivo.
            return body
        # DEFAULT = COM cabecalho, 100% dos casos. O `#TCF.8\n` infla o
        # single-col em 7 B, e isso e' INEVITAVEL — o arquivo se auto-explica em vez de
        # depender de quem o produziu. Supersede o default do ADR-0029 (ver ADR-0034).
        #
        # POLARIDADE: camada de BORDA, a ultima coisa do encode. Troca
        # `1 escape por LITERAL` por `1 byte por TRANSICAO`, com FLOOR nunca-pior que ja'
        # inclui o custo do proprio sufixo. Sufixo vazio = a grafia de hoje, byte a byte.
        # So' aqui e no tipado: orfao (`stamp=False`) nao tem cabecalho onde declarar, e
        # `.8M`/`.8H`/spec ficam de fora deste weld.
        from tcf.composicional.polaridade import polariza

        sufixo, body = polariza(body)
        # bN DE DOMINIO (ADR-0036): mais candidatos do MESMO min(). Coluna
        # de cardinalidade baixa gasta ~3 B/linha em `^N`; com `k` distintos bastam
        # ceil(log2(k)) BITS. Nunca-pior: o FLOOR so' troca se encolher.
        from tcf.composicional.dominio_bn import candidatos as _bn_cands

        # So' o modo `B` (dominio primeiro) concorre por DEFAULT. O `C` (dominio por ultimo)
        # e' ~1 B menor e por isso venceria SEMPRE num min() cego — mas ele NAO STREAMA: o
        # leitor precisa do payload inteiro antes de emitir o 1o valor (17x mais buffer numa
        # coluna de 2000 linhas, lab 2026-07-27-2211). Trocar streaming por 1 byte, calado,
        # seria a decisao errada tomada pelo criterio errado. O `C` fica DECODAVEL (wire
        # produzido por outra ponta le' normalmente) e o opt-in de emissao e' T-BN-LOTE.
        _bn = _bn_cands(
            data, lambda vs: _encode_column(vs, header="val", cfg=cfg), None
        )
        _cands = [magic + sufixo + "\n" + body] + _bn[:1]
        return min(_cands, key=lambda w: len(w.encode("utf-8")))
    if isinstance(data, list) and not data:
        # [] FLAT (canonicidade do vazio): a forma flat passa a
        # expressar a lista vazia como '#TCF.8\n' (7 B), em vez de fugir pro .8H '#D0'
        # (11 B). Simetrico ao decode (disc '' + corpo vazio -> []). Colunas vazias
        # ANINHADAS nao passam aqui (o .8H usa `if cols[key] else ''`, hierarchical.py:499),
        # entao a mudanca e' isolada ao top-level. kwargs so'-flat rejeitados (mesmo contrato
        # do .8H). Re-pina test_core_rt/test_f0/test_hierarchical (wire re-pinavel, ADR-0024).
        from tcf.multi.core import MAGIC_SINGLE_V3

        _rejeita_kwargs_flat_no_8h(
            parallel=parallel,
            nature=nature,
            layers=layers,
            fallback=fallback,
            min_header=min_header,
            min_len=min_len,
            sort_by=sort_by,
            name=name,
            stamp=stamp,
            drop_names=drop_names,
        )
        return MAGIC_SINGLE_V3.decode("utf-8") + "\n"
    _tipado = _tipo_single_col(data)
    if _tipado is not None:
        # SINGLE-COL TIPADO (weld #4a/#4b 2026-07-24 p/ bool; GENERALIZADO 2026-07-25 p/ numero
        # e p/ conviver com null). Antes ia tudo pro .8H — um envelope de estrutura aninhada
        # (`#V`/count/`[]`) gasto so' pra PRESERVAR o tipo de uma coluna plana. Agora o tipo e'
        # 1 char de TAG no indice 6, e o corpo e' o core de sempre.
        #
        # Candidatos de MODO competindo no FLOOR (a variavel `modo`; o '~' e' conceitual, NAO
        # vai no wire):
        #   A core   '#TCF.8<tag>\n<core>'    -> reusa _encode_column (seq-RLE/aliases de graca).
        #                                      Para a tag b o corpo e' grafado em SLOTS
        #                                      (null=0/false=1/true=2, ADR-0038) — mesma
        #                                      tabela do denso b2.
        #   B denso  '#TCF.8b1<n>\n<b64>'     -> bit-pack 1 bit/elem; bool SEM null
        #      denso  '#TCF.8b2<n>\n<b64>'     -> bit-pack 2 bits/elem; bool COM null (ternario)
        # O denso e' bool-only por construcao: o dominio e' IMPLICITO e congelado
        # (b1: false=0/true=1; b2: null=0/false=1/true=2, 3 reservado). Weld b2:
        # lab 2026-07-31-2350-denso-b2-ternario, ADR-0037.
        # min() nunca-pior ENTRE os candidatos (materializa e emite o menor). Refino do
        # preditor (sem materializar os dois) -> .9 (T-TYPED-SINGLECOL-MODE-HEURISTIC).
        from tcf.multi.core import MAGIC_SINGLE_V3

        tag, render = _tipado
        # PORTA TIPADA ABERTA A SPEC E A `min_len`.
        #
        # Antes, `nature=` e `min_len=` eram recusados aqui — a rota tipada nao aceitava
        # NENHUM dos dois mecanismos que o inteiro precisa, e `"entra int, spec int, devolve
        # int"` nao era expressavel em rota alguma. Medido no lab de conformidade: o int ja'
        # percorre o MESMO caminho que bool/float/str em todos os regimes (muda a tag, nao o
        # mecanismo) — faltava so' a porta.
        #
        # O spec entra DEPOIS do `render` (a grafia decimal e' o que ele transforma) e
        # compete no MESMO `min()` — como o bool ja' faz com o denso. Nao e' rota nova.
        _rejeita_kwargs_flat_no_8h(
            parallel=parallel,
            layers=layers,
            fallback=fallback,
            min_header=min_header,
            sort_by=sort_by,
            name=name,
            stamp=stamp,
            drop_names=drop_names,
        )
        if nature is not None:
            from tcf.natures import _valida_emissao

            _valida_emissao(nature, where="schema=")
        magic = MAGIC_SINGLE_V3.decode("utf-8")
        tem_nulo = any(x is None for x in data)
        corpo_core = _encode_column(
            [None if x is None else render(x) for x in data],
            header="val",
            side=side_outputs,
            cfg=cfg,
            min_len=min_len,
        )
        # POLARIDADE: mais um candidato do MESMO min(), nao um caminho
        # a parte. O sufixo e' pontuacao e a tag e' letra/digito, entao `#TCF.8n!` se le
        # sem ambiguidade — e nenhum discriminador de hoje (`M`/`H`/`b`/`n`/`s`/espaco) e'
        # pontuacao. Sufixo vazio -> este candidato E' o core, e o min() nao muda nada.
        from tcf.composicional.polaridade import polariza

        _suf, _corpo_pol = polariza(corpo_core)
        candidatos = [f"{magic}{tag}\n{corpo_core}"]
        if _suf:
            candidatos.append(f"{magic}{tag}{_suf}\n{_corpo_pol}")

        # bN DE DOMINIO TIPADO — so' p/ NUMERO.
        #
        # A objecao antiga ("o wire `#TCF.8B…` devolve STRING e a rota tipada tem de
        # preservar o tipo") continua valendo, e e' exatamente por isso que a tag vai DENTRO
        # do cabecalho: `#TCF.8nB<w><n>`. Isso NAO e' grafia nova — o `#TCF.8bB` (lazy bool,
        # ADR-0039) ja' usa esta forma exata desde 2026-08-01. O corpo e' o mesmo
        # `candidatos()` do bN de sempre; o decode reescreve o cabecalho e delega.
        #
        # So' o modo `B` concorre, pela MESMA razao da rota flat: o `C` e' ~1 B menor e
        # venceria sempre num min() cego, mas nao streama (dominio depois do payload —
        # medido: 100% do fio antes do 1o valor, contra 2,1-7,0% do `B`).
        #
        # `bool` NAO entra: o denso b1/b2 tem dominio IMPLICITO e vence por construcao
        # (medido: 47 B contra 57 B sem null; 79 B contra 92 B com null). `s` tambem nao —
        # a rota flat ja' consulta o bN pra string.
        if tag == "n":
            from tcf.composicional.dominio_bn import candidatos as _bn_cands

            _grafias = [None if x is None else render(x) for x in data]
            for _c in _bn_cands(
                _grafias, lambda vs: _encode_column(vs, header="val", cfg=cfg), None
            )[:1]:
                # A tag entra no indice 6, empurrando o disc pro 7 — o mesmo slot posicional
                # de `b1`/`b2`/`bB` (ADR-0029). Custo: 1 byte.
                candidatos.append(_c[:6] + tag + _c[6:])

        if tag == "b":
            import base64

            from tcf.bitpack import pack_w

            if tem_nulo:
                # DENSO b2 TERNARIO (ADR-0037): dominio implicito CONGELADO
                # null=0, false=1, true=2 (3 = reservado, fail-loud no decode). Medido:
                # 546 B (core) -> 79 B p/ n=200, vence ate' n=3.
                idx = [0 if x is None else (2 if x else 1) for x in data]
                b64 = base64.b64encode(pack_w(idx, 2)).decode("ascii")
                candidatos.append(f"{magic}b2{len(data):x}\n{b64}")
            else:
                idx = [1 if x else 0 for x in data]  # dominio implicito FIXO (canonico)
                b64 = base64.b64encode(pack_w(idx, 1)).decode("ascii")
                # `n` em HEX: len(hex(n)) <= len(dec(n)) p/ TODO n >= 0 -- propriedade matematica,
                # nunca pior, O(1). Parse e' POSICIONAL (modo = 1o char), entao hex nao colide
                # com o namespace do <modo>.
                candidatos.append(f"{magic}b1{len(data):x}\n{b64}")

        # SPEC NA ROTA TIPADA (weld EXP-018): mais um candidato do MESMO min(), aplicado
        # sobre a grafia que o `render` produz. O header leva a tag E o `:id`
        # (`#TCF.8n [nome]:ipad`) — o slot do indice 7 comporta os dois, verificado.
        # Vem por ULTIMO na lista para so' vencer com margem estrita (mesma ordem
        # load-bearing do periodico no ADR-0040).
        if nature is not None:
            from tcf.natures.templated_checked import encode_value as _nat_enc

            _grafado = [None if x is None else render(x) for x in data]
            _pares = [
                (None, "empty_value") if g is None else _nat_enc(nature, g)
                for g in _grafado
            ]
            _corpo_nat = _encode_column(
                [p for p, _ in _pares],
                header="val",
                cfg=cfg,
                min_len=min_len,
            )
            candidatos.append(
                f"{magic}{tag} {name or ''}:{nature.wire_id}\n{_corpo_nat}"
            )
            if side_outputs is not None:
                _st = _nature_apply_stats(nature, [s for _, s in _pares])
                _st["used"] = None  # preenchido apos o min(), abaixo
                side_outputs.nature_apply = {"val": _st}

        # FLOOR: a variavel `modo` = argmin. Empate fica no 1o (core, mais inspecionavel).
        _venc = min(candidatos, key=lambda w: len(w.encode("utf-8")))
        if nature is not None and side_outputs is not None:
            side_outputs.nature_apply["val"]["used"] = _venc is candidatos[-1]
        return _venc
    # FORMA REGISTROS -> `#TCF.8R` (ADR-0049). A grafia da entrada e' METADADO, nao rota:
    # canoniza `list[dict]` retangular nas colunas dela e segue pela rota `.8M`, trocando
    # so' o discriminador na saida. Custa ZERO byte (o `R` ocupa o slot do `M`) e nao pode
    # piorar, porque `corpo(.8M) = min(tcf, raw, dict, split) <= corpo(.8H) = tcf`.
    _colunas_de_registros = _registros_flat(data)
    if _colunas_de_registros is not None:
        if sort_by is not None:
            # NAO liberado junto com a solda, e de proposito. O `sort_by` e' order-free:
            # ele devolveria a lista do usuario REORDENADA. Em colunas isso ja' e' o
            # contrato; numa lista de registros a ordem e' a unidade que o chamador ve', e
            # trocar um erro alto por um reordenamento calado e' exatamente o silencio que
            # este formato recusa. Se for liberado um dia, e' com aviso proprio.
            raise ValueError(
                "sort_by nao vale em lista de registros: ele e' order-free e devolveria a "
                "lista REORDENADA, silenciosamente. Passe a tabela como dict de colunas "
                "(`{col: [...]}`), onde a troca de ordem e' o contrato declarado, ou "
                "ordene a lista voce mesmo antes de encodar."
            )
        data = _colunas_de_registros
    if _tabela_flat(data):
        from tcf.multi import _encode_multi

        _dados_ordenados = None
        if sort_by is not None:
            # O-FMT-02: reordena linhas pela coluna-chave (order-free). E' so'
            # um pre-encode transform; output e' TCF normal, decode retorna a
            # ordem ordenada (ordem original NAO recuperavel).
            if sort_by not in data:
                raise ValueError(
                    f"sort_by: coluna '{sort_by}' inexistente; colunas: {list(data)}"
                )
            # Havia aqui um `raise` para colunas de tamanhos diferentes, e ele era CODIGO
            # MORTO: este bloco so' roda dentro de `_tabela_flat(data)`, que ja' recusa
            # tabela ragged antes (`len(tamanhos) != 1 -> False`, acima). Um dict ragged
            # nunca chegava nesta linha: ele cai na rota `.8H`, que rejeita o kwarg com a
            # mensagem generica de kwargs so'-flat. Removido em 2026-09-01.
            key_col = data[sort_by]
            order = sorted(range(len(key_col)), key=lambda i: str(key_col[i]))
            # FLOOR do sort (H-14-08, 2026-09-01): a ordenacao vira CANDIDATO em vez de
            # ordem. O contrato do `sort_by` JA' e' order-free, entao passa-lo AUTORIZA o
            # encoder a reordenar; nada o obriga a reordenar quando isso PIORA. E piora com
            # frequencia: a permutacao da chave agrupa os iguais dela e desarruma todas as
            # outras colunas, medido em +52,1% numa tabela de 6 colunas independentes (e em
            # -43,0% quando elas sao funcao da chave, que e' o outro extremo). Aqui os dois
            # sao encodados e sai o menor, do mesmo jeito que o `.8M` ja' faz por coluna.
            _dados_ordenados = {c: [v[i] for i in order] for c, v in data.items()}
        # FLOOR: a nature NAO e' mais
        # pre-transformacao FORCADA — os SPECS descem pro _encode_multi, que a faz
        # COMPETIR no min() por coluna (encoda original vs nature-transformada, fica
        # a menor). So' as colunas onde a nature vence ganham ':id'. Safe-by-
        # construction: nunca pior que o baseline (resolve a regressao F4).
        if nature_per_col:
            # Coluna que NAO existe na tabela era filtrada CALADA aqui (`if name in data`)
            # — o usuario pedia spec e nao recebia, sem aviso. O `.8H` JA' falhava alto em
            # path inexistente ("nao e' folha ESCALAR do dataset"); isto alinha o `.8M`.
            #
            _desconhecidas = [c for c in nature_per_col if c not in data]
            if _desconhecidas:
                raise ValueError(
                    f"schema: coluna(s) {_desconhecidas} nao existe(m) na tabela "
                    f"(colunas: {list(data)}) — o spec seria descartado calado "
                    f"(T-NATURE-IGNORADA-CALADA)"
                )
        # `{col: None}` = coluna SEM nature continua valido (contrato pre-existente).
        nature_specs = (
            {name: spec for name, spec in nature_per_col.items() if spec is not None}
            if nature_per_col
            else None
        )

        def _emite(_tab):
            return _encode_multi(
                _tab,
                side_outputs=side_outputs,
                parallel=parallel,
                cfg=cfg,
                fallback=fallback,
                min_header=min_header,
                min_len=min_len,
                nature_specs=nature_specs,
                drop_names=drop_names,
            )

        _wire = _emite(data)
        if _dados_ordenados is not None:
            _ord = _emite(_dados_ordenados)
            if len(_ord.encode("utf-8")) < len(_wire.encode("utf-8")):
                _wire = _ord
        if _colunas_de_registros is not None:
            # A troca do discriminador (ADR-0049). O corpo e o meta sao os do `.8M`; o `R`
            # so' registra a forma de origem, e por ocupar o mesmo slot nao soma byte.
            from tcf.wire import DISC_RECORDS, MAGIC_BASE, MAGIC_MULTI

            assert _wire.startswith(MAGIC_MULTI), (
                f"rota de registros nao emitiu multi: {_wire[:12]!r}"
            )
            return MAGIC_BASE + DISC_RECORDS + _wire[len(MAGIC_MULTI) :]
        return _wire
    # ROTA LAZY BOOL .8bB (ADR-0039): uniao bool+str(+null) — hoje cai no `.8H` e
    # fail-loud; o lazy e' o unico candidato que preserva o tipo. kwargs so'-flat
    # rejeitados ANTES de emitir (mesmo contrato do tipado/.8H); se o lazy NAO se
    # oferece (LF em extra / w>8), cai no `.8H` abaixo, que fail-loud na uniao.
    _lazy = _encode_lazy_bool(data, side=side_outputs)
    if _lazy is not None:
        _rejeita_kwargs_flat_no_8h(
            parallel=parallel,
            nature=nature,
            layers=layers,
            fallback=fallback,
            min_header=min_header,
            min_len=min_len,
            sort_by=sort_by,
            name=name,
            stamp=stamp,
            drop_names=drop_names,
        )
        # A coluna tem tipos MISTURADOS, e isso e' anomalia de origem, nao capacidade
        # pedida: o TCF preserva os dois tipos aqui (rota lazy, ADR-0039) mas as outras
        # duas familias RECUSAM a mesma coluna, entao o mesmo dado passa ou nao passa
        # conforme a forma de entrada. Avisar e' o que o formato deve ao chamador; quem
        # quer o silencio higieniza na fonte, que e' onde o problema nasce.
        import warnings

        # O `None` e' membro legitimo da uniao e NAO e' booleano: soma-lo aos bools
        # mentia na contagem e, pior, fazia dois perfis diferentes gerarem o MESMO
        # texto, que o `__warningregistry__` do Python deduplica por (mensagem, local).
        # A segunda coluna mista ficava CALADA.
        _n_bool = sum(1 for x in data if type(x) is bool)
        _n_str = sum(1 for x in data if type(x) is str)
        _n_nulo = sum(1 for x in data if x is None)
        _nulos = f", {_n_nulo} nulo(s)" if _n_nulo else ""
        warnings.warn(
            f"coluna de tipos MISTOS (bool e str): {_n_bool} booleano(s) e "
            f"{_n_str} string(s){_nulos} na mesma coluna. O round-trip e' exato pela "
            f"rota lazy `#TCF.8bB` (single-col), mas a MESMA coluna e' recusada como "
            f"`dict` (`#TCF.8M`) e como dataset (`#TCF.8H`). Separe por tipo na origem, "
            f"ou converta a coluna toda para string.",
            UserWarning,
            stacklevel=2,
        )
        return _lazy
    # ROTA HIERARQUICA .8H (dispatch type-coherent, Passo 2, API unica): tudo que NAO e'
    # flat puro — lista vazia/tipada/list[dict], dict objeto/ragged/tipado, escalar solto,
    # `{}`. Simetrico ao decode (que rota pelo magic `#TCF.8H`). kwargs so'-flat = fail-loud.
    _rejeita_kwargs_flat_no_8h(
        parallel=parallel,
        nature=nature,
        layers=layers,
        fallback=fallback,
        min_header=min_header,
        min_len=min_len,
        sort_by=sort_by,
        name=name,
        stamp=stamp,
        drop_names=drop_names,
    )
    from tcf.hierarchical import _encode_hierarchical

    return _encode_hierarchical(
        data, nature_per_col=nature_per_col, side_outputs=side_outputs
    )


def _encode_column(
    values: list[str | None],
    *,
    header: str = "val",
    side: SideOutputs | None = None,
    cfg: PipelineConfig = DEFAULT_PIPELINE,
    min_len: int | None = None,
) -> str:
    """Codifica os literais em ordem de primeira ocorrência. O slot 0 é de None."""
    seen = dict.fromkeys(values)
    tem_nulo = None in seen
    if tem_nulo:
        del seen[None]
    unicas = list(seen)
    del seen

    # O diagnóstico também expõe a cadência quando a dica do OBAT está desligada.
    medir_cadencia = cfg.pre_pass and (cfg.obat_shape_preserve or side is not None)
    escolher_min_len = cfg.pre_pass and min_len is None
    cadence_detected = False
    if medir_cadencia or escolher_min_len or side is not None:
        valores_lit = [s for s in values if s is not None] if tem_nulo else values
        features = analyze_column(valores_lit, n_unicas=len(unicas))
        del valores_lit
        if medir_cadencia:
            cadence_detected, cadence_info = detect_cadence_from_features(
                features, unicas
            )
        if escolher_min_len:
            min_len = detect_min_len_from_features(features)

    if min_len is None:
        min_len = 3

    used_hint = cadence_detected and cfg.obat_shape_preserve
    tokenize = processar_with_hint if used_hint else processar
    tokens, obat_log = tokenize(unicas, min_len=min_len, coletar_log=side is not None)

    syn = HCCSeqRLE() if cfg.hcc_seq_rle else M8AVirtualRefsSyntax()
    syn.coletar_trace = side is not None
    body = syn.encode(values, unicas, tokens, header)

    if side is not None:
        side.column_features = features
        side.cadence_detected = cadence_detected
        side.cadence_info = (
            cadence_info
            if medir_cadencia
            else {"rule_hit": None, "reason": "pre_pass disabled by cfg"}
        )
        side.min_len = min_len
        side.obat_log = obat_log
        side.obat_used_hint = used_hint
        side.hcc_trace = syn.get_trace()
        side.hcc_rede = syn.get_rede()
        # seq_rle_runs so' existe em HCCSeqRLE; M8AVirtualRefsSyntax nao tem
        side.seq_rle_runs = syn.get_seq_info() if hasattr(syn, "get_seq_info") else []
        side.body_bytes = len(body.encode("utf-8"))

    return body
