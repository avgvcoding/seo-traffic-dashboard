## What changed and why

## How it was tested

## Checklist

- [ ] `uv run python scripts/check.py` passes, or the commands below
- [ ] `uv run python -m ruff check .`
- [ ] `uv run python -m ruff format --check .`
- [ ] `uv run python -m mypy src tests app.py`
- [ ] `uv run python -m sqlfluff lint src`
- [ ] `uv run python -m pytest --cov=gsc --cov-branch`
- [ ] `uv run python -m gsc.warehouse`
- [ ] `uv run python -m pip_audit --ignore-vuln CVE-2026-137940`
- [ ] Documentation and CHANGELOG.md updated if behaviour changed
- [ ] No real Search Console data or secrets included
