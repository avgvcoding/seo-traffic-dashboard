import pandas as pd
import pytest

from gsc.drops import ctr_drops


def frame(rows: list[list[object]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["page", "clicks", "impressions", "ctr", "position"])


def test_ranking_and_filters() -> None:
    prev = frame(
        [
            ["big", 600, 10000, 0.06, 3],
            ["small", 100, 200, 0.50, 2],
            ["tiny", 40, 50, 0.80, 1],
            ["up", 10, 1000, 0.01, 5],
        ]
    )
    cur = frame(
        [
            ["big", 400, 10000, 0.04, 5],
            ["small", 20, 200, 0.10, 2],
            ["tiny", 0, 50, 0, 1],
            ["up", 20, 1000, 0.02, 5],
        ]
    )
    out = ctr_drops(cur, prev, "page")
    assert list(out["page"]) == ["big", "small"]
    assert out["clicks_lost"].tolist() == pytest.approx([200, 80])
    assert out["position_change"].iloc[0] == 2


def test_no_common_items() -> None:
    out = ctr_drops(frame([["a", 1, 500, 0.002, 1]]), frame([["b", 1, 500, 0.002, 1]]), "page")
    assert out.empty and "clicks_lost" in out.columns


def test_min_impressions_applies_to_both_periods() -> None:
    out = ctr_drops(frame([["new", 5, 500, 0.01, 3]]), frame([["new", 25, 50, 0.50, 3]]), "page")
    assert out.empty
