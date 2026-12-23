"""llm_query — gadget auxiliar (NAO TCF-core): geracao de QUERY DE CONSULTA por LLM.

Os runners avaliam consultas geradas a partir do schema e da pergunta.
Dependem de EncodeConfig, ausente da API pública atual.

NAO faz parte do pacote `tcf-format` (fica fora do wheel/sdist; dev-only sob src/).
Consome `tcf` (encode/EncodeConfig), `scripts/dataset_reader`, `tests/fixtures`.
Os runners (`run_*.py`) sao scripts standalone: cada um insere o proprio dir +
repo-root no sys.path e importa os irmaos flat (`from llm_eval... import`,
`import data_sources`, `from run_m1_codegen import ...`).

Roadmap: T-RECOVER-LLM-SCHEMA-MODE — spin-off recomendado quando maduro.
"""
__all__: list[str] = []
