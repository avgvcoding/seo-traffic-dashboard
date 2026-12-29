"""Rank items whose click-through rate fell between two periods."""

import pandas as pd


def ctr_drops(
    current: pd.DataFrame, previous: pd.DataFrame, key: str, min_impressions: int = 100
) -> pd.DataFrame:
    """Return items with a lower CTR than before, biggest estimated click loss first.

    Only items present in both periods with at least ``min_impressions``
    impressions in each period are considered. ``position_change`` is current minus
    previous, so a positive value means the ranking got worse.
    """
    merged = current.merge(previous, on=key, how="inner", suffixes=("", "_prev"))
    merged["prev_ctr"] = merged["ctr_prev"]
    merged["position_change"] = merged["position"] - merged["position_prev"]
    merged["clicks_lost"] = (merged["prev_ctr"] - merged["ctr"]) * merged["impressions"]
    keep = (
        (merged["impressions"] >= min_impressions)
        & (merged["impressions_prev"] >= min_impressions)
        & (merged["ctr"] < merged["prev_ctr"])
    )
    columns = [key, "impressions", "prev_ctr", "ctr", "position_change", "clicks_lost"]
    return merged.loc[keep, columns].sort_values("clicks_lost", ascending=False, ignore_index=True)
