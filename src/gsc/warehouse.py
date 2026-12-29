"""Load two periods into SQLite and run data-quality checks.

``python -m gsc.warehouse`` runs the command in ``gsc.warehouse_cli``.
"""

import csv
import io
import sqlite3
from collections.abc import Mapping
from contextlib import closing
from dataclasses import dataclass
from importlib.resources import files

import pandas as pd

from gsc.load import Period

_SQL = files("gsc") / "sql"
_TABLES = ("daily", "queries", "pages")
_CSV_FILES = ("chart.csv", "queries.csv", "pages.csv")


@dataclass
class Reconciliation:
    """Totals of one table: rows and clicks in the raw CSV, then rows, clicks and
    impressions as parsed and as loaded.
    """

    period: str
    table: str
    raw: tuple[int, int]
    parsed: tuple[int, int, int]
    loaded: tuple[int, int, int]

    @property
    def matches(self) -> bool:
        return self.raw == self.parsed[:2] and self.parsed == self.loaded


def _read(*parts: str) -> str:
    return _SQL.joinpath(*parts).read_text(encoding="utf-8")


def _frames(period: Period) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    return period.daily, period.queries, period.pages


def connect(current: Period, previous: Period) -> sqlite3.Connection:
    """Return an in-memory database holding both periods."""
    con = sqlite3.connect(":memory:")
    con.executescript(_read("schema.sql"))
    for name, period in (("current", current), ("previous", previous)):
        for table, frame in zip(_TABLES, _frames(period), strict=True):
            frame.assign(period=name).to_sql(table, con, if_exists="append", index=False)
    return con


def offending_rows(con: sqlite3.Connection) -> dict[str, list[str]]:
    """Return each check's name with its offending rows as text."""
    names = sorted(
        entry.name for entry in _SQL.joinpath("checks").iterdir() if entry.name.endswith(".sql")
    )
    found = {}
    for name in names:
        cursor = con.execute(_read("checks", name))
        columns = [column[0] for column in cursor.description]
        # repr keeps control characters from an export out of the terminal.
        found[name.removesuffix(".sql")] = [
            ", ".join(f"{column}={value!r}" for column, value in zip(columns, row, strict=True))
            for row in cursor
        ]
    return found


def run_checks(con: sqlite3.Connection) -> dict[str, int]:
    """Return each check's name with the number of offending rows."""
    return {name: len(rows) for name, rows in offending_rows(con).items()}


def raw_totals(data: bytes) -> tuple[int, int]:
    """Return the data rows and click total of a CSV file, read without pandas."""
    # The csv module stops at 128 KiB per field by default, which pandas does not.
    csv.field_size_limit(max(csv.field_size_limit(), len(data)))
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    # pandas skips blank lines before the header, so do the same.
    column = next(row for row in reader if "".join(row).strip()).index("Clicks")
    rows = clicks = 0
    for row in reader:
        # Blank lines are not rows.
        if len(row) > 1 or "".join(row).strip():
            rows += 1
            clicks += int(float(row[column].replace(",", "").replace("%", "")))
    return rows, clicks


def reconcile(
    con: sqlite3.Connection,
    current: Period,
    previous: Period,
    current_files: Mapping[str, bytes],
    previous_files: Mapping[str, bytes],
) -> list[Reconciliation]:
    """Compare the raw CSV files, what was parsed from them and the loaded tables."""
    results = []
    for name, period, exports in (
        ("current", current, current_files),
        ("previous", previous, previous_files),
    ):
        by_name = {filename.lower(): data for filename, data in exports.items()}
        for table, filename, frame in zip(_TABLES, _CSV_FILES, _frames(period), strict=True):
            loaded = con.execute(
                # The table name is one of _TABLES, never input.
                "SELECT COUNT(*), COALESCE(SUM(clicks), 0), COALESCE(SUM(impressions), 0) "  # noqa: S608
                f"FROM {table} WHERE period = ?",
                (name,),
            ).fetchone()
            parsed = (len(frame), int(frame["clicks"].sum()), int(frame["impressions"].sum()))
            raw = raw_totals(by_name[filename])
            results.append(Reconciliation(name, table, raw, parsed, loaded))
    return results


def sql_ctr_drops(
    con: sqlite3.Connection, min_impressions: int = 100, label: str = "page"
) -> pd.DataFrame:
    """Return the same rows as ``gsc.drops.ctr_drops`` for "page" or "query", computed in SQL."""
    source = {"page": "pages", "query": "queries"}[label]
    params: dict[str, str | int] = {"source": source, "min_impressions": min_impressions}
    frame = pd.read_sql_query(_read("ctr_drops.sql"), con, params=params)
    return frame.rename(columns={"item": label})


def check_periods(current: Period, previous: Period) -> dict[str, int]:
    """Run every check on the two periods in a throwaway database."""
    with closing(connect(current, previous)) as con:
        return run_checks(con)


if __name__ == "__main__":
    from gsc.warehouse_cli import main

    main()
