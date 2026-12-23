<!-- l10n: doc_id=contributing · lang=en · canonical -->
**English** · [Português](CONTRIBUTING.pt-BR.md)

# Contributing to TCF

What you need to work **on** TCF. To *use* it, the [README](README.md) and the
[manual](docs/README.md) are enough.

The canonical guide for conventions, evidence gates and the rules that hold across
the repo is [`AGENTS.md`](AGENTS.md). Start there.

## First-time setup (dev)

```bash
# Clone + install dev deps
git clone https://github.com/LeoPR/TCF.git && cd TCF
pip install -e ".[dev]"

# (recommended) install pre-commit hooks
pre-commit install

# Run hooks on all files (optional, baseline)
pre-commit run --all-files
```

Configured hooks (see [`.pre-commit-config.yaml`](.pre-commit-config.yaml)):
- `ruff` lint + format
- `detect-secrets` (scan)
- basics: trailing-whitespace, end-of-file-fixer, check-merge-conflict, check-added-large-files
- custom: blocks cache dirs (`__pycache__/`, `.pytest_cache/`, etc.) accidentally staged

## Running tests

The portable suite uses the datasets in Git. To include local SQLite hubs,
run `python -m pytest -q`. See [dataset setup](datasets/README.md).

```bash
python -m pytest -q -m "not requires_data"
python -m pytest -q tests/test_regression_v1_baseline.py tests/test_real_world_snapshots.py
```

The second command runs both regression gates required for core changes.
The [repository map](MAP.md) covers the library in `src/tcf/`, the Shaper
in `src/shaper/` and the supporting tools in `scripts/`.
