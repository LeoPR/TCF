"""TCF — Tabular Compact Format.

Use encode para gerar texto TCF, decode para reconstruir os dados
e view para consultar colunas sob demanda. O contrato das rotas e
opções está em docs/reference/api.md.
"""

from tcf.decoder import decode
from tcf.encoder import encode
from tcf.natures import (
    SPEC_CPF,
    SPEC_CNPJ,
    SPEC_IP,
    SPEC_DATA_ISO,
    SPEC_INT_PAD,
    SPEC_REGISTRY,
    TemplatedCheckedSpec,
    TemplatedPaddedSpec,
)
from tcf.pipeline import PipelineConfig
from tcf.schema import ColumnSchema, TableSchema, build_schema
from tcf.side_outputs import SideOutputs
from tcf.view import Filtered, LazyTCF, view

__version__ = "0.8.5"

__all__ = [
    "encode",
    "decode",
    "SideOutputs",
    "build_schema",
    "TableSchema",
    "ColumnSchema",
    # Natures (ADR-0015):
    "TemplatedCheckedSpec",
    "TemplatedPaddedSpec",
    "SPEC_CPF",
    "SPEC_CNPJ",
    "SPEC_IP",
    "SPEC_DATA_ISO",
    "SPEC_INT_PAD",
    "SPEC_REGISTRY",
    "PipelineConfig",
    "view",
    "LazyTCF",
    "Filtered",
]
