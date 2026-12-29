"""Plain-English findings from two periods."""

import pandas as pd

from gsc.load import Period
from gsc.metrics import change, totals


def _describe(name: str, current: int, previous: int) -> str:
    fraction = change(current, previous)
    if fraction is None:
        return f"{name} went from 0 to {current:,}"
    if current == previous:
        return f"{name} were unchanged at {current:,}"
    direction = "rose" if fraction > 0 else "fell"
    return f"{name} {direction} {abs(fraction):.1%} ({previous:,} to {current:,})"


def _days(count: int) -> str:
    return f"{count} day{'' if count == 1 else 's'}"


def insights(
    current: Period, previous: Period, page_drops: pd.DataFrame, groups: pd.DataFrame
) -> list[str]:
    """Return findings on traffic change, the largest page drop and the best keyword group.

    ``page_drops`` and ``groups`` are the sorted outputs of ``ctr_drops`` and
    ``group_queries``.
    """
    findings = []
    if not current.daily.empty and not previous.daily.empty:
        now, before = totals(current.daily), totals(previous.daily)
        clicks = _describe("Clicks", now.clicks, before.clicks)
        impressions = _describe("impressions", now.impressions, before.impressions)
        findings.append(f"{clicks} and {impressions}.")
    if not page_drops.empty:
        worst = page_drops.iloc[0]
        findings.append(
            f"Largest CTR drop: {worst['page']} went from {worst['prev_ctr']:.1%} "
            f"to {worst['ctr']:.1%}, an estimated {round(worst['clicks_lost']):,} clicks lost."
        )
    if not groups.empty:
        best = groups.iloc[0]
        findings.append(
            f'Best keyword group by clicks: "{best["group"]}" with {int(best["clicks"]):,} clicks.'
        )
    return findings


def period_warning(current: Period, previous: Period) -> str | None:
    """Return warnings when the periods are out of order or differ in number of days."""
    warnings = []
    if (
        not current.daily.empty
        and not previous.daily.empty
        and current.daily["date"].min() <= previous.daily["date"].max()
    ):
        warnings.append(
            "The current period does not start after the previous period ends, so the uploads "
            "may be swapped, the same, or overlapping."
        )
    days, previous_days = len(current.daily), len(previous.daily)
    if days != previous_days:
        warnings.append(
            f"The current period covers {_days(days)} and the previous period "
            f"{_days(previous_days)}, so changes in totals may be misleading."
        )
    return " ".join(warnings) or None
