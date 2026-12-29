import pandas as pd
import pytest

from gsc.drops import ctr_drops
from gsc.groups import group_queries
from gsc.insights import insights, period_warning
from gsc.load import Period, load_export
from gsc.sample_data import PLANTED_PAGE, generate


def periods() -> tuple[Period, Period]:
    cur, prev = generate()
    return load_export(cur), load_export(prev)


def test_findings_cite_numbers() -> None:
    cur, prev = periods()
    drops = ctr_drops(cur.pages, prev.pages, "page")
    text = insights(cur, prev, drops, group_queries(cur.queries))
    drop = next(t for t in text if PLANTED_PAGE in t)
    assert "6.0%" in drop and "2.0%" in drop and "360" in drop
    assert any("click" in t.lower() and "%" in t for t in text)


def test_empty_data_skips_sentences() -> None:
    cur, _ = periods()
    empty = Period(cur.daily.head(0), cur.queries.head(0), cur.pages.head(0))
    assert insights(empty, empty, pd.DataFrame(), pd.DataFrame()) == []


def test_length_warning() -> None:
    cur, prev = periods()
    assert period_warning(cur, prev) is None
    short = Period(prev.daily.head(7), prev.queries, prev.pages)
    warning = period_warning(cur, short)
    assert warning is not None
    assert "28" in warning and "7" in warning


@pytest.mark.parametrize("swapped", [True, False])
def test_order_warning(swapped: bool) -> None:
    cur, prev = periods()
    warning = period_warning(prev, cur) if swapped else period_warning(cur, cur)
    assert warning is not None
    assert "swapped" in warning and "overlap" in warning


def test_order_and_length_warnings_combine() -> None:
    cur, _ = periods()
    short = Period(cur.daily.head(7), cur.queries, cur.pages)
    warning = period_warning(cur, short)
    assert warning is not None
    assert "swapped" in warning and "7 days" in warning


def test_warning_with_empty_daily() -> None:
    cur, _ = periods()
    empty = Period(cur.daily.head(0), cur.queries, cur.pages)
    assert period_warning(empty, empty) is None
    assert "0 days" in str(period_warning(empty, cur))
    assert "0 days" in str(period_warning(cur, empty))


def test_single_day_wording() -> None:
    cur, prev = periods()
    one = Period(prev.daily.tail(1), prev.queries, prev.pages)
    warning = period_warning(cur, one)
    assert warning is not None
    assert "previous period 1 day," in warning
