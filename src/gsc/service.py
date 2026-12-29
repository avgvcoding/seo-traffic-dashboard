"""Load, check and summarise two periods, without any UI code."""

from collections.abc import Sequence
from dataclasses import dataclass

import pandas as pd

from gsc.drops import ctr_drops
from gsc.groups import group_queries
from gsc.insights import insights, period_warning
from gsc.load import LoadError, Period, check_duplicates, load_export, unzip
from gsc.metrics import change, totals
from gsc.sample_data import generate
from gsc.warehouse import check_periods

Uploads = Sequence[tuple[str, bytes]]


@dataclass
class Card:
    label: str
    value: str
    delta: str | None
    lower_is_better: bool = False


@dataclass
class TabData:
    daily: pd.DataFrame
    top_pages: pd.DataFrame
    page_drops: pd.DataFrame
    query_drops: pd.DataFrame
    groups: pd.DataFrame
    findings: list[str]


def read_upload(uploads: Uploads) -> dict[str, bytes]:
    """Return CSV files by name from one uploaded zip or from loose CSV files."""
    if not any(name.lower().endswith(".zip") for name, _ in uploads):
        check_duplicates(name for name, _ in uploads)
        return dict(uploads)
    if len(uploads) > 1:
        raise LoadError("Upload one zip or the three CSV files, not both or several zips")
    return unzip(uploads[0][1])


def load_sample() -> tuple[Period, Period]:
    """Return the made-up (current, previous) periods."""
    current, previous = generate()
    return load_export(current), load_export(previous)


def load_periods(current: Uploads, previous: Uploads) -> tuple[Period, Period]:
    """Load both uploads, saying which period could not be read."""
    periods = []
    for label, uploads in (("Current", current), ("Previous", previous)):
        try:
            periods.append(load_export(read_upload(uploads)))
        except LoadError as error:
            raise LoadError(f"{label} period: {error}") from error
    return periods[0], periods[1]


def warnings_for(current: Period, previous: Period) -> list[str]:
    """Return failed data checks and period mismatches as sentences for the user."""
    warnings = [
        f"Data check failed: {name.replace('_', ' ')} ({count} row{'' if count == 1 else 's'})"
        for name, count in check_periods(current, previous).items()
        # period_warning below says the same in plainer words.
        if count and name != "period_overlap"
    ]
    mismatch = period_warning(current, previous)
    return [*warnings, mismatch] if mismatch else warnings


def cards(current: Period, previous: Period) -> list[Card]:
    """Totals from the date file with their change against the previous period."""
    now, before = totals(current.daily), totals(previous.daily)
    clicks = change(now.clicks, before.clicks)
    impressions = change(now.impressions, before.impressions)
    # CTR and position mean nothing for a period that was never shown.
    comparable = now.impressions > 0 and before.impressions > 0
    return [
        Card("Clicks", f"{now.clicks:,}", None if clicks is None else f"{clicks:+.1%}"),
        Card(
            "Impressions",
            f"{now.impressions:,}",
            None if impressions is None else f"{impressions:+.1%}",
        ),
        Card(
            "CTR",
            f"{now.ctr:.2%}",
            f"{(now.ctr - before.ctr) * 100:+.2f} pts" if comparable else None,
        ),
        # A lower position number is a better ranking.
        Card(
            "Avg position",
            f"{now.position:.1f}",
            f"{now.position - before.position:+.1f}" if comparable else None,
            lower_is_better=True,
        ),
    ]


def _daily(current: Period, previous: Period) -> pd.DataFrame:
    """Both periods' dates, numbered by day of period so they can be overlaid."""
    frames = [
        period.daily.assign(
            period=name, day=(period.daily["date"] - period.daily["date"].min()).dt.days + 1
        )
        for name, period in (("previous", previous), ("current", current))
    ]
    return pd.concat(frames, ignore_index=True)


def tab_data(
    current: Period,
    previous: Period,
    min_impressions: int,
    rules: dict[str, list[str]],
) -> TabData:
    """Compute everything the dashboard tabs show."""
    page_drops = ctr_drops(current.pages, previous.pages, "page", min_impressions)
    groups = group_queries(current.queries, rules)
    return TabData(
        daily=_daily(current, previous),
        top_pages=current.pages.sort_values("clicks", ascending=False, ignore_index=True),
        page_drops=page_drops,
        query_drops=ctr_drops(current.queries, previous.queries, "query", min_impressions),
        groups=groups,
        findings=insights(current, previous, page_drops, groups),
    )
