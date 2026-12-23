"""Controles das etapas opcionais do encoder.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PipelineConfig:
    """Opções de encode(..., layers=...). OBAT e HCC base continuam ativos.

    pre_pass escolhe min_len e detecta cadência. Sem essa etapa, o mínimo
    automático é 3. Um min_len explícito tem precedência em ambos os casos.
    obat_shape_preserve permite ao OBAT repetir a forma anterior com cadência.
    hcc_seq_rle agrupa sequências de composições com delta constante.
    """

    pre_pass: bool = True
    obat_shape_preserve: bool = True
    hcc_seq_rle: bool = True


DEFAULT_PIPELINE = PipelineConfig()
