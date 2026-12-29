# Contributing

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
Report security problems as described in [SECURITY.md](SECURITY.md), not in a public issue.

## Setup

Install [uv](https://docs.astral.sh/uv/), then:

```sh
uv sync
uv run gsc-dashboard
```

Check commands use `uv run python -m ...` because some Windows Application Control policies block
`.exe` launchers. If `gsc-dashboard` is blocked, run `uv run python -m streamlit run app.py`.

## Checks

Run all local checks with one command before you open a pull request:

```sh
uv run python scripts/check.py                # add --skip-audit when offline
```

It runs these, and reports every failure:

```sh
uv run python -m ruff check .
uv run python -m ruff format --check .
uv run python -m mypy src tests app.py
uv run python -m sqlfluff lint src
uv run python -m pytest --cov=gsc --cov-branch
uv run python -m gsc.warehouse
uv run python -m pip_audit --ignore-vuln CVE-2026-137940
```

The tests fail below 90% coverage (lines and branches). `pip_audit` needs network access.

**GitHub Actions is currently turned off for this repository**, so the local command above is the
gate. When it is turned on, CI runs the same checks on Ubuntu and Windows with Python 3.12, 3.13 and 3.14, on every push and
pull request (a pull request from a branch of this repository is covered by its push), and uploads
a coverage report for each combination. It also scans the history for secrets with gitleaks, and
CodeQL runs in a separate workflow; neither is part of `scripts/check.py`.

A pre-commit configuration also runs Ruff, mypy, SQLFluff and checks for trailing whitespace,
missing final newlines, invalid YAML and private keys on each commit. The first run downloads the hooks:

```sh
uv run python -m pre_commit install
```

## Where tests go

- `tests/unit`: one module at a time.
- `tests/integration`: several modules together, including the SQLite checks.
- `tests/e2e`: the rendered dashboard or a running server.

File names must be unique across the three folders.

## Dependencies

`uv.lock` holds some compiled packages (`numpy`, `pandas`, `mypy`, `regex`) below their newest
release, because some Windows Application Control policies block newer builds. `uv lock` keeps the
locked versions. Do not run `uv lock --upgrade`; upgrade one package with
`uv lock --upgrade-package <name>` and run the checks on Windows. `pyproject.toml` does not enforce
this, so review version changes in dependency update pull requests.

The build backend, `hatchling`, is pinned in `[build-system]` and updated by hand.

## Updating uv

The uv version used by CI is the `version` input of `setup-uv` in `.github/workflows/ci.yml` and
`release.yml`, updated by hand.

## Updating gitleaks

The version and checksum are in the `env` block of the `secrets` job in `.github/workflows/ci.yml`.

1. Pick a release from the [gitleaks releases](https://github.com/gitleaks/gitleaks/releases).
2. Set `GITLEAKS_VERSION` to its number, without the `v`.
3. From that release's `gitleaks_<version>_checksums.txt`, copy the SHA-256 of
   `gitleaks_<version>_linux_x64.tar.gz` into `GITLEAKS_SHA256`.
4. Open a pull request. The secret scan job fails if the download does not match.

## Releasing

1. Set the version in `pyproject.toml`, run `uv lock`, and date the entry in `CHANGELOG.md`.
2. After the change is on `main`, push a tag `v<version>`, for example `v1.0.0`.

The release workflow runs CI, fails if the tag does not match the version, builds the package,
starts the installed wheel to check that it reports healthy, attests the build provenance and
creates the GitHub release. GitHub offers attestations for public repositories; private ones need
GitHub Enterprise Cloud. Verify a downloaded file with
`gh attestation verify <file> --repo <owner>/<repository>`.

## Branches and commits

- Branch from `main`, for example `feat/position-chart` or `fix/blank-ctr`.
- Start each commit message with a type, then a short summary: `feat: add position chart`,
  `fix: accept blank CTR`, `docs: explain export steps`.
- Keep one change per pull request, and add or update tests for changed behaviour.
- Use made-up data only. Never commit a real Search Console export, a password or a `.env` file.
