import pandas as pd
import pytest

from gsc.groups import classify, group_queries


@pytest.mark.parametrize(
    "query,group",
    [
        ("GreenLeaf price", "brand"),
        ("aloe vera price", "price"),
        ("how to water a cactus", "how-to"),
        ("nursery near me", "near me"),
        ("costa farms", "other"),
    ],
)
def test_classify(query: str, group: str) -> None:
    assert classify(query) == group


def test_group_totals() -> None:
    q = pd.DataFrame(
        {
            "query": ["cactus price", "rose cost"],
            "clicks": [1, 3],
            "impressions": [100, 100],
            "ctr": [0.01, 0.03],
            "position": [2, 2],
        }
    )
    row = group_queries(q).iloc[0]
    assert (row["group"], row["queries"], row["clicks"]) == ("price", 2, 4)
    assert row["ctr"] == pytest.approx(0.02)
