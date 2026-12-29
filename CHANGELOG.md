# Changelog

This file follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-29

### Added

- Upload of a current and a previous Search Console export, as a zip or three CSV files.
- Summary cards and tabs for trends, top pages, CTR drops, keyword groups and insights.
- Bundled sample data for a made-up plant shop, and a command that writes it as zips.
- Ten SQL data-quality checks on in-memory SQLite, runnable on the sample data or on two export
  zips, and an SQL version of the CTR drops used to cross-check the pandas result.
- `gsc-dashboard` command that starts the packaged app.
- Optional password prompt through `DASHBOARD_PASSWORD`, off by default, limited to 5 wrong
  attempts per browser session.
- Upload limit of 5 MB per file.
- Rejection of infinite, non-numeric and very large numbers, and no error details in the browser.
- Offending rows and a raw CSV, parsed and loaded reconciliation in the `gsc.warehouse` output.
- SQLFluff linting, pre-commit file checks and build provenance attestation for releases.
- CI on Ubuntu and Windows, secret scanning, CodeQL and release workflows, tests, a local check
  script and project documents.
