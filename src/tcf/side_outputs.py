"""Diagnósticos opcionais de encode (ADR-0014).

O encoder monta o log do OBAT e o trace do HCC sob demanda.
Em tabelas, per_col guarda o diagnóstico de cada coluna.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tcf.column_features import ColumnFeatures


@dataclass
class SideOutputs:
    """Recipiente pra side outputs capturados durante encode."""

    # --- Natures / CAMADA 0 (pre-tx por natureza, ADR-0015) ---
    # apply-rate do encode_value, por coluna:
    #   {col_name: {'spec', 'total', 'compressible', 'apply_rate', 'by_status'}}
    # Single-col usa a chave 'val'. So' populado se nature/nature_per_col foi
    # passado E side_outputs nao e' None. NAO afeta os bytes do .tcf — e'
    # telemetria do efeito colateral (quantos valores comprimiram vs cairam
    # literal). Habilita auto-detect informado no futuro (Fase 3 schema natures).
    nature_apply: dict | None = None

    # --- Pre-pass (per coluna) ---
    column_features: "ColumnFeatures | None" = None
    cadence_detected: bool | None = None
    cadence_info: dict | None = None
    min_len: int | None = None

    # --- OBAT (per coluna) ---
    obat_log: str | None = None
    obat_used_hint: bool | None = None  # True = processar_with_hint, False = canonical

    # --- HCC (per coluna) ---
    hcc_trace: str | None = None
    hcc_rede: str | None = None
    seq_rle_runs: list[dict] = field(default_factory=list)

    # --- Bytes (per coluna, util pra schema builder/estatisticas) ---
    # body_bytes = tamanho do CANDIDATO TCF da coluna (a coluna FOI encodada nesse
    # tamanho antes do min() V2-A escolher) — telemetria valida de custo de
    # compute/memoria do pipeline. NAO e' necessariamente o que foi pro body:
    # ver emitted_bytes/emitted_mode (semanticas DISTINTAS por decisao do owner,
    # BUG-07 T-QA-8 F0 2026-07-10).
    body_bytes: int | None = None
    # Bytes REALMENTE emitidos no body da coluna + modo vencedor do min()
    # ('tcf'|'raw'|'dict'|'split'). Capturados NO PONTO da selecao em
    # multi/core.py — a contagem ja' existe pro size do header (zero passada
    # extra; "contar no processo, nao no fim"). So' multi-col; None em single.
    emitted_bytes: int | None = None
    emitted_mode: str | None = None

    # --- Multi-col (so' populado se input foi dict) ---
    multi_info: dict | None = None
    per_col: dict[str, "SideOutputs"] | None = None

    # --- Hierarquico #TCF1H (E3, 2026-07-17; populado pela rota #TCF1H de encode(x, side_outputs=)) ---
    # {'root_kind': 'dataset'|'D'|'E'|'O'|'V', 'n_records', 'n_cols',
    #  'cols': {'controle': n, 'dado': n}, 'fields': [nomes de topo]}.
    # per_col e' reusado: chave = 'path/kind' da coluna (controle E dado), valor =
    # SideOutputs do encode L1 daquela coluna. Zero custo extra (o L1 ja' computa);
    # e' a ponte oficial pra warnings estruturados/profiler/schema-tool sobre
    # hierarquia (H-HIER-SIDEOUTPUTS-01) — "so' detecta, NUNCA arruma".
    hier_info: dict | None = None
