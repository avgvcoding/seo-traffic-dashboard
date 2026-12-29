# Architecture

## Data flow

```mermaid
flowchart LR
    upload["Upload (zip or CSVs)"] --> clean["Cleaning<br>load.py"]
    sample["Sample data<br>sample_data.py"] --> clean
    clean --> checks["SQL checks<br>warehouse.py + SQLite"]
    clean --> analysis["Analysis<br>metrics, drops, groups, insights"]
    checks -- warnings --> ui["UI<br>app.py + ui/"]
    checks --> command["python -m gsc.warehouse<br>warehouse_cli.py"]
    analysis --> ui
    cli["gsc-dashboard<br>cli.py"] --> ui
```

Each run of the page loads both periods, runs the checks, then computes and draws the results.
`service.py` does the loading, checking and computing without any UI code. A failed check shows a
warning and the dashboard still renders. A file that cannot be read shows an error and stops.

## Modules

| Path | What it does |
|---|---|
| `app.py` | Root entry point for `streamlit run app.py`; calls `gsc.app.main` |
| `src/gsc/cli.py` | The `gsc-dashboard` command: starts Streamlit on the packaged app, listening locally with the upload limit |
| `src/gsc/app.py` | The page: inputs, errors, warnings and results |
| `src/gsc/service.py` | Reads uploads, loads both periods, collects warnings, builds the cards and tab data |
| `src/gsc/auth.py` | Compares the typed password with `DASHBOARD_PASSWORD`; defines the attempt cap |
| `src/gsc/ui/password.py` | Optional password prompt with the attempt cap |
| `src/gsc/ui/sidebar.py` | Sample data switch, uploads, impression threshold, group words |
| `src/gsc/ui/tabs.py` | Summary cards and the five tabs |
| `src/gsc/load.py` | Reads zips and CSVs, checks columns, converts text to numbers and dates |
| `src/gsc/metrics.py` | Totals, weighted CTR and position, change between periods |
| `src/gsc/drops.py` | Ranks pages or queries whose CTR fell |
| `src/gsc/groups.py` | Assigns queries to keyword groups and totals each group |
| `src/gsc/insights.py` | Writes the findings, and warns when periods overlap, look swapped or differ in length |
| `src/gsc/warehouse.py` | Loads both periods into SQLite, runs the checks, reconciliation and SQL CTR drops |
| `src/gsc/warehouse_cli.py` | Command line output for `python -m gsc.warehouse` |
| `src/gsc/sql/` | Table schema and `all_rows` view, `ctr_drops.sql` and one file per check in `checks/` |
| `src/gsc/sample_data.py` | Generates the made-up exports with a fixed seed and a planted CTR drop |

## Tests

| Path | Scope |
|---|---|
| `tests/unit/` | One module at a time, with small hand-written inputs |
| `tests/integration/` | Several modules together: zip to insights, `service.py`, and SQLite checks, reconciliation and the SQL and pandas CTR drops compared |
| `tests/e2e/` | The whole page through Streamlit's `AppTest`, and a real server process |

## SQL checks

| Check | Reports |
|---|---|
| `clicks_over_impressions` | Rows with more clicks than impressions |
| `ctr_mismatch` | Rows whose CTR differs from clicks / impressions by more than 0.001, or is not 0 without impressions |
| `ctr_out_of_range` | Rows with a CTR below 0 or above 1 |
| `date_gaps` | A day missing or repeated within a period |
| `duplicate_keys` | A date, query or page repeated within a period |
| `missing_values` | Empty or NULL values |
| `negative_values` | Negative clicks or impressions |
| `period_overlap` | A current period that does not start after the previous one ends |
| `position_below_one` | Rows that were shown but have a position below 1 |
| `query_clicks_over_daily` | A period whose query clicks exceed its daily total |

The row checks read `all_rows`, a view of the three tables defined in `schema.sql`. The dashboard
leaves out `period_overlap`, because `insights.py` already warns about the same thing.

The dashboard computes CTR drops with pandas. `ctr_drops.sql` does the same for pages and queries,
and the tests compare the two results.

The command also reconciles the data rows and click totals of the raw CSV files, read with Python's
`csv` module, with what pandas parsed and what was loaded.

## Why SQLite

It ships with Python, needs no server or credentials, and can live in memory, so uploaded data is
not written to a database file. It is enough to express the checks as plain SQL.

## Why word rules

Every grouping can be explained by pointing at a word, the words can be edited in the sidebar, and
no model or training data is needed. The cost is that they do not understand meaning or spelling
variants, and unmatched queries end up in "other".

## Limits on scale

- Everything is held in memory, for one pair of exports at a time.
- The database is rebuilt and the analysis repeated each time a sidebar value changes.
- Each file is limited to 5 MB.
- A number above 10^12 in either direction is rejected as unreadable input.
- Search Console exports at most 1,000 query rows and 1,000 page rows.
- This is built for small exports on one machine. It has no stored history, user accounts or live
  Search Console API connection, and has not been load tested.
