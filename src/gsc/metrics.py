"""Summary totals and period-over-period changes."""

from dataclasses import dataclass

import pandas as pd


@dataclass
class Totals:
    clicks: int
    impressions: int
    ctr: float
    position: float


def totals(df: pd.DataFrame) -> Totals:
    """Sum clicks and impressions; CTR and position are weighted by impressions."""
    clicks = int(df["clicks"].sum())
    impressions = int(df["impressions"].sum())
    if impressions == 0:
        return Totals(clicks, 0, 0.0, 0.0)
    position = float((df["position"] * df["impressions"]).sum() / impressions)
    return Totals(clicks, impressions, clicks / impressions, position)


def change(current: float, previous: float) -> float | None:
    """Fractional change from previous to current, or None when previous is 0."""
    if previous == 0:
        return None
    return (current - previous) / previous
