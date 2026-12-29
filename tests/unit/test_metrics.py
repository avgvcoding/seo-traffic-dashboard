import pandas as pd
import pytest

from gsc.metrics import Totals, change, totals


def frame(rows: list[list[float]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["clicks", "impressions", "ctr", "position"])


def test_weighted() -> None:
    t = totals(frame([[10, 100, 0.10, 1.0], [10, 900, 0.011, 11.0]]))
    assert (t.clicks, t.impressions) == (20, 1000)
    assert t.ctr == pytest.approx(0.02)
    assert t.position == pytest.approx(10.0)


def test_empty() -> None:
    assert totals(frame([])) == Totals(0, 0, 0.0, 0.0)


def test_change() -> None:
    assert change(120, 100) == pytest.approx(0.2)
    assert change(5, 0) is None
