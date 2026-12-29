import io
import sqlite3
import subprocess
import sys
import zipfile
from contextlib import closing
from pathlib import Path

import pandas as pd
import pytest

from gsc.drops import ctr_drops
from gsc.load import Period, load_export
from gsc.sample_data import generate
from gsc.warehouse import (
    Reconciliation,
    check_periods,
    connect,
    raw_totals,
    reconcile,
    sql_ctr_drops,
)
from gsc.warehouse_cli import main


def periods() -> tuple[Period, Period]:
    cur, prev = generate()
    return load_export(cur), load_export(prev)


def test_sample_data_passes() -> None:
    result = check_periods(*periods())
    assert len(result) == 10 and not any(result.values())


def test_checks_can_fail() -> None:
    cur, prev = periods()
    cur.pages.loc[0, "clicks"] = cur.pages["impressions"].iloc[0] + 1
    assert check_periods(cur, prev)["clicks_over_impressions"] == 1


def test_ctr_mismatch_can_fail() -> None:
    cur, prev = periods()
    cur.queries["ctr"] += 0.002 * (cur.queries.index == 0)
    prev.daily["ctr"] -= 0.002 * (prev.daily.index == 0)
    assert check_periods(cur, prev)["ctr_mismatch"] == 2


def test_duplicate_keys_can_fail() -> None:
    cur, prev = periods()
    cur.pages = pd.concat([cur.pages, cur.pages.head(1)], ignore_index=True)
    assert check_periods(cur, prev)["duplicate_keys"] == 2


def test_missing_values_can_fail() -> None:
    cur, prev = periods()
    cur.queries.loc[0, "query"] = ""
    prev.pages.loc[0, "position"] = float("nan")
    assert check_periods(cur, prev)["missing_values"] == 2


def test_query_clicks_over_daily_can_fail() -> None:
    cur, prev = periods()
    cur.queries.loc[0, "clicks"] = cur.daily["clicks"].sum() + 1
    assert check_periods(cur, prev)["query_clicks_over_daily"] == 1


def test_reconciles_rows_and_totals() -> None:
    cur, prev = periods()
    query = "SELECT COUNT(*), SUM(clicks) FROM daily WHERE period = 'current'"
    with closing(connect(cur, prev)) as con:
        rows = con.execute(query).fetchone()
    assert rows == (len(cur.daily), cur.daily["clicks"].sum())


@pytest.mark.parametrize("label", ["page", "query"])
@pytest.mark.parametrize("min_impressions", [0, 100, 3000, 5000, 100_000])
def test_sql_matches_pandas(label: str, min_impressions: int) -> None:
    cur, prev = periods()
    attribute = {"page": "pages", "query": "queries"}[label]
    now, before = getattr(cur, attribute), getattr(prev, attribute)
    # Low impressions in only one period must exclude the item from both versions.
    before.loc[0, "impressions"] = 50
    now.loc[1, "impressions"] = 50
    with closing(connect(cur, prev)) as con:
        from_sql = sql_ctr_drops(con, min_impressions, label)
    pd.testing.assert_frame_equal(
        from_sql.reset_index(drop=True),
        ctr_drops(now, before, label, min_impressions).reset_index(drop=True),
        check_dtype=False,
    )


def test_view_holds_every_row_of_the_three_tables() -> None:
    cur, prev = periods()
    with closing(connect(cur, prev)) as con:
        counts = dict(con.execute("SELECT source, COUNT(*) FROM all_rows GROUP BY source"))
    assert counts == {
        "daily": len(cur.daily) + len(prev.daily),
        "queries": len(cur.queries) + len(prev.queries),
        "pages": len(cur.pages) + len(prev.pages),
    }


@pytest.mark.parametrize("column", ["clicks", "impressions"])
def test_negative_values_can_fail(column: str) -> None:
    cur, prev = periods()
    cur.pages.loc[0, column] = -1
    assert check_periods(cur, prev)["negative_values"] == 1


@pytest.mark.parametrize("ctr", [-0.1, 1.5])
def test_ctr_out_of_range_can_fail(ctr: float) -> None:
    cur, prev = periods()
    cur.queries.loc[0, "ctr"] = ctr
    assert check_periods(cur, prev)["ctr_out_of_range"] == 1


def test_position_below_one_can_fail() -> None:
    cur, prev = periods()
    cur.pages.loc[0, "position"] = 0.5
    # A row never shown has no position.
    cur.pages.loc[1, ["impressions", "clicks"]] = 0
    cur.pages.loc[1, ["ctr", "position"]] = 0.0
    assert check_periods(cur, prev)["position_below_one"] == 1


def test_ctr_on_zero_impressions_is_a_mismatch() -> None:
    cur, prev = periods()
    cur.pages.loc[0, ["impressions", "clicks"]] = 0
    cur.pages.loc[0, "ctr"] = 0.5
    assert check_periods(cur, prev)["ctr_mismatch"] == 1


def test_date_gap_can_fail() -> None:
    cur, prev = periods()
    cur.daily = cur.daily.drop(index=3)
    assert check_periods(cur, prev)["date_gaps"] == 1


def test_duplicate_date_can_fail() -> None:
    cur, prev = periods()
    prev.daily = pd.concat([prev.daily, prev.daily.head(1)], ignore_index=True)
    assert check_periods(cur, prev)["date_gaps"] == 1


def test_swapped_periods_can_fail() -> None:
    cur, prev = periods()
    assert check_periods(prev, cur)["period_overlap"] == 1


def test_overlapping_periods_can_fail() -> None:
    cur, prev = periods()
    cur.daily.loc[0, "date"] = prev.daily["date"].max()
    assert check_periods(cur, prev)["period_overlap"] == 1


def test_connections_are_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[sqlite3.Connection] = []

    def record(current: Period, previous: Period) -> sqlite3.Connection:
        opened.append(connect(current, previous))
        return opened[-1]

    monkeypatch.setattr("gsc.warehouse.connect", record)
    check_periods(*periods())
    with pytest.raises(sqlite3.ProgrammingError):
        opened[0].execute("SELECT 1")


def _write_zip(path: Path, files: dict[str, bytes]) -> str:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    path.write_bytes(buffer.getvalue())
    return str(path)


def test_main_checks_sample_data(capsys: pytest.CaptureFixture[str]) -> None:
    main([])
    assert "period_overlap: 0" in capsys.readouterr().out


def test_main_checks_given_exports(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    current, previous = generate()
    cur = _write_zip(tmp_path / "current.zip", current)
    prev = _write_zip(tmp_path / "previous.zip", previous)
    main([cur, prev])
    assert "period_overlap: 0" in capsys.readouterr().out
    with pytest.raises(SystemExit) as stop:
        main([prev, cur])
    assert stop.value.code == 1
    assert "period_overlap: 1" in capsys.readouterr().out


@pytest.mark.parametrize("content", [None, b"not a zip"])
def test_main_bad_input(tmp_path: Path, content: bytes | None) -> None:
    good = _write_zip(tmp_path / "good.zip", generate()[0])
    bad = tmp_path / "bad.zip"
    if content is not None:
        bad.write_bytes(content)
    with pytest.raises(SystemExit) as stop:
        main([good, str(bad)])
    # A message as the exit code is printed to stderr with status 1.
    assert "Previous export" in str(stop.value.code)
    assert "bad.zip" in str(stop.value.code)


def test_main_needs_two_exports() -> None:
    with pytest.raises(SystemExit) as stop:
        main(["only.zip"])
    assert "Usage" in str(stop.value.code)


def _reconcile(cur: Period, prev: Period) -> list[Reconciliation]:
    with closing(connect(cur, prev)) as con:
        return reconcile(con, cur, prev, *generate())


def test_reconcile_matches_every_period_and_table() -> None:
    cur, prev = periods()
    rows = _reconcile(cur, prev)
    assert [(row.period, row.table) for row in rows] == [
        (period, table)
        for period in ("current", "previous")
        for table in ("daily", "queries", "pages")
    ]
    assert all(row.matches for row in rows)
    clicks = cur.daily["clicks"].sum()
    assert rows[0].raw == (28, clicks)
    assert rows[0].parsed == rows[0].loaded == (28, clicks, rows[0].parsed[2])


def test_reconcile_accepts_empty_tables() -> None:
    cur, prev = periods()
    current_files, previous_files = generate()
    current_files["Queries.csv"] = b"Top queries,Clicks,Impressions,CTR,Position\n"
    cur.queries = cur.queries.head(0)
    with closing(connect(cur, prev)) as con:
        rows = reconcile(con, cur, prev, current_files, previous_files)
    assert rows[1].matches and rows[1].loaded == (0, 0, 0)


@pytest.mark.parametrize("change", ["row", "clicks"])
def test_reconcile_detects_parsing_loss(change: str) -> None:
    cur, prev = periods()
    if change == "row":
        cur.pages = cur.pages.iloc[1:]
    else:
        cur.pages["clicks"] += cur.pages.index == 0
    rows = _reconcile(cur, prev)
    assert [(row.period, row.table) for row in rows if not row.matches] == [("current", "pages")]


def test_raw_totals_reads_the_file_without_pandas() -> None:
    data = (
        b'\xef\xbb\xbfTop pages,Clicks,Impressions\r\n"a,\nb","1,200",2000\r\n\r\n  \r\nc,3,4\r\n'
    )
    assert raw_totals(data) == (2, 1203)


def test_raw_totals_accepts_a_very_long_field() -> None:
    assert raw_totals(b"Top pages,Clicks\n" + b"a" * 200_000 + b",1\n") == (1, 1)


def test_module_still_runs_as_a_command() -> None:
    done = subprocess.run(
        [sys.executable, "-W", "error", "-m", "gsc.warehouse"], capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
    assert "current pages: ok (rows 8/8/8" in done.stdout


@pytest.mark.parametrize(
    "tamper",
    [
        "DELETE FROM pages WHERE rowid = 1",
        "UPDATE pages SET clicks = clicks + 1 WHERE rowid = 1",
        "UPDATE pages SET impressions = impressions + 1 WHERE rowid = 1",
    ],
)
def test_main_fails_on_reconciliation_mismatch(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tamper: str
) -> None:
    def tampered(current: Period, previous: Period) -> sqlite3.Connection:
        con = connect(current, previous)
        con.execute(tamper)
        return con

    monkeypatch.setattr("gsc.warehouse.connect", tampered)
    with pytest.raises(SystemExit) as stop:
        main([])
    assert stop.value.code == 1
    assert "current pages: MISMATCH" in capsys.readouterr().out


def test_main_shows_first_offending_rows(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    current, previous = generate()
    header = b"Top pages,Clicks,Impressions,CTR,Position\n"
    current["Pages.csv"] = header + b"".join(b"p%d,2,1,200%%,1\n" % n for n in range(5))
    cur = _write_zip(tmp_path / "current.zip", current)
    prev = _write_zip(tmp_path / "previous.zip", previous)
    with pytest.raises(SystemExit):
        main([cur, prev])
    out = capsys.readouterr().out
    assert (
        "clicks_over_impressions: 5\n"
        "  source='pages', period='current', item='p0'\n"
        "  source='pages', period='current', item='p1'\n"
        "  source='pages', period='current', item='p2'\n"
        "  ... 2 more\n"
    ) in out


def test_raw_totals_skips_blank_lines_before_the_header() -> None:
    assert raw_totals(b"\r\n\nTop queries,Clicks\nrose,2\n") == (1, 2)
