"""Assinatura do contrato de leitura, independente da versão do pacote (ADR-0001)."""

import re

FORMAT_VERSION = (1, 0)
_major, _minor = FORMAT_VERSION
MAGIC_BASE = f"#TCF{_major}" + (f".{_minor}" if _minor else "")
DISC_RECORDS = "R"
MAGIC_MULTI = MAGIC_BASE + "M"
MAGIC_HIER_STR = MAGIC_BASE + "H"
MAGIC_RECORDS = MAGIC_BASE + DISC_RECORDS
MAGIC_BASE_B = MAGIC_BASE.encode("ascii")
MAGIC_MULTI_B = MAGIC_MULTI.encode("ascii")
MAGIC_HIER_B = MAGIC_HIER_STR.encode("ascii")
MAGIC_RECORDS_B = MAGIC_RECORDS.encode("ascii")

# Ler a versão inteira evita interpretar o início de 10 ou 1.1 como versão 1.
# O ponto isolado continua disponível como delimitador de polaridade.
_SIGNATURE = re.compile(r"#TCF(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)")


def looks_versioned(line: str) -> bool:
    """Um literal seguido de uma referência também pode formar uma assinatura."""
    return line.startswith("#TCF") and _SIGNATURE.match(line) is not None


def check_signature(text: str) -> bool:
    """Retorna False para coluna avulsa. Versão explícita desconhecida é erro."""
    match = _SIGNATURE.match(text)
    if match is None:
        return False
    if match.group() != MAGIC_BASE:
        raise ValueError(
            f"versao desconhecida {text[: min(24, match.end())]!r}, esperado {MAGIC_BASE}. "
            "Use o pacote que gravou o arquivo para recodificar os dados."
        )
    return True
