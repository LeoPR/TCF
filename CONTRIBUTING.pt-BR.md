<!-- l10n: doc_id=contributing · lang=pt-BR · source_lang=en -->
[English](CONTRIBUTING.md) · **Português**

# Contribuir com o TCF

O que você precisa para mexer **no** TCF. Para *usar*, o [README](README.pt-BR.md) e o
[manual](docs/README.md) bastam.

O guia canônico das convenções, dos gates de evidência e das regras que valem no repo
inteiro é o [`AGENTS.md`](AGENTS.md). Comece por ele.

## First-time setup (dev)

```bash
# Clone + install dev deps
git clone https://github.com/LeoPR/TCF.git && cd TCF
pip install -e ".[dev]"

# (recomendado) instalar pre-commit hooks
pre-commit install

# Rodar hooks em todos arquivos (opcional, baseline)
pre-commit run --all-files
```

Hooks configurados (ver [`.pre-commit-config.yaml`](.pre-commit-config.yaml)):
- `ruff` lint + format
- `detect-secrets` (scan)
- basicos: trailing-whitespace, end-of-file-fixer, check-merge-conflict, check-added-large-files
- custom: bloqueia cache dirs (`__pycache__/`, `.pytest_cache/`, etc.) acidentalmente staged

## Como testar

A suíte portátil usa os dados versionados. Para incluir os hubs SQLite locais,
execute `python -m pytest -q`. Veja a [configuração dos dados](datasets/README.md).

```bash
python -m pytest -q -m "not requires_data"
python -m pytest -q tests/test_regression_v1_baseline.py tests/test_real_world_snapshots.py
```

O segundo comando executa os dois grupos de regressão obrigatórios para
alterações no núcleo. O [mapa](MAP.md) identifica a biblioteca em `src/tcf/`,
o Shaper em `src/shaper/` e as ferramentas de suporte em `scripts/`.
