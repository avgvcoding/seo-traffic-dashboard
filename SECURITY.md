# Security

## Supported versions

| Version | Security fixes |
|---|---|
| 1.0.x | Yes |
| Older | No |

## Data handled

The dashboard reads Google Search Console CSV exports: daily totals, search queries and page
URLs. Uploads are processed in memory. The app does not write them to disk or a database, and
sends them nowhere. They travel from your browser to the machine running the app, so put HTTPS
in front of it if that is not your own machine.

## Upload limits

- Each uploaded file is limited to 5 MB (`server.maxUploadSize` in `.streamlit/config.toml`).
- Each CSV file is limited to 5 MB, whether uploaded on its own or inside a zip.
- The `gsc-dashboard` command sets the same 5 MB upload limit as `.streamlit/config.toml`.
- Only `Chart.csv`, `Queries.csv` and `Pages.csv` are read from a zip, without extracting to disk.

## Errors and numbers

- Error details and tracebacks are not shown in the browser (`client.showErrorDetails = "none"`).
- Infinite, non-numeric and very large values (beyond 10^12) in an export are rejected.

## Password

Set the `DASHBOARD_PASSWORD` environment variable to require a password. It is not set by
default, and `.env.example` is not loaded automatically.

The password is a basic gate only:

- One shared password, with no user accounts.
- After 5 wrong passwords the browser session is refused. Reloading the page starts a new session,
  so this slows guessing by hand but does not stop automated guessing. There is no lockout by
  address or account.
- No HTTPS of its own, so without it the password travels in clear text.

Both start commands listen on `127.0.0.1` only, unless you override `--server.address`. Do not rely
on the password alone to expose the app to the internet.

## Automated scanning

GitHub secret scanning with push protection and Dependabot alerts are on. The workflows below are
defined but GitHub Actions is currently turned off for this repository, so run
`uv run python scripts/check.py`, which includes the dependency audit, before each push.

When it is turned on, GitHub Actions runs a dependency audit and a gitleaks secret scan on every branch push and on pull
requests, and CodeQL analyses the Python code and the workflows (also weekly).

## Known advisory

The dependency audit ignores one advisory, [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
(CVE-2026-137940, moderate): `pillow` 13.0.0, installed by Streamlit, can crash in `ImageMath`
divide or modulo. This app does not call `ImageMath` or accept image uploads, and no fixed
release existed on 2026-12-29. Remove `--ignore-vuln` from `.github/workflows/ci.yml` once a
fixed version of `pillow` is available. All other advisories still fail the build.

## Reporting a problem

Report security problems through GitHub private vulnerability reporting: the repository's
Security tab, then "Report a vulnerability". Please do not open a public issue.
Include the version, the steps to reproduce and the effect, using made-up data only.

This is a small project maintained on a best-effort basis. Expect an acknowledgement within 7 days
and an assessment within 30 days. Fixes are released for the supported versions.
