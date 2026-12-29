"""Summary cards and the dashboard tabs."""

import pandas as pd
import plotly.express as px
import streamlit as st

from gsc.load import Period
from gsc.service import TabData, cards, tab_data

_PERCENT = "percent"
_CONFIG = {
    "page": st.column_config.TextColumn("Page"),
    "query": st.column_config.TextColumn("Query"),
    "group": st.column_config.TextColumn("Group"),
    "queries": st.column_config.NumberColumn("Queries"),
    "clicks": st.column_config.NumberColumn("Clicks"),
    "impressions": st.column_config.NumberColumn("Impressions"),
    "ctr": st.column_config.NumberColumn("CTR", format=_PERCENT),
    "prev_ctr": st.column_config.NumberColumn("Previous CTR", format=_PERCENT),
    "position": st.column_config.NumberColumn("Position", format="%.1f"),
    "position_change": st.column_config.NumberColumn("Position change", format="%.1f"),
    "clicks_lost": st.column_config.NumberColumn("Clicks lost", format="%.0f"),
}


def _table(frame: pd.DataFrame) -> None:
    st.dataframe(frame, hide_index=True, width="stretch", column_config=_CONFIG)


def render_cards(current: Period, previous: Period) -> None:
    """Show the summary cards."""
    shown = cards(current, previous)
    for column, card in zip(st.columns(len(shown)), shown, strict=True):
        column.metric(
            card.label,
            card.value,
            card.delta,
            delta_color="inverse" if card.lower_is_better else "normal",
        )


def _trends(daily: pd.DataFrame) -> None:
    for metric in ("clicks", "impressions"):
        figure = px.line(
            daily,
            x="day",
            y=metric,
            color="period",
            markers=True,
            hover_data=["date"],
            title=f"{metric.capitalize()} by day of period",
        )
        st.plotly_chart(figure, width="stretch")


def _top_pages(pages: pd.DataFrame) -> None:
    st.caption("Current period, most clicks first.")
    _table(pages)


def _drops(pages: pd.DataFrame, queries: pd.DataFrame) -> None:
    st.caption(
        "Lower CTR than the previous period. Estimated clicks lost = current impressions x "
        "(previous CTR - current CTR). A positive position change means a worse ranking."
    )
    for title, name, drops in (("Pages", "pages", pages), ("Queries", "queries", queries)):
        st.subheader(title)
        if drops.empty:
            st.info(f"No {name} with a CTR drop at this impression threshold.")
        else:
            _table(drops)


def _groups(groups: pd.DataFrame) -> None:
    if groups.empty:
        st.info("No queries to group.")
        return
    st.plotly_chart(
        px.bar(groups, x="group", y="clicks", title="Clicks by keyword group (current period)"),
        width="stretch",
    )
    _table(groups)


def render_tabs(
    current: Period,
    previous: Period,
    min_impressions: int,
    rules: dict[str, list[str]],
) -> None:
    """Draw every tab."""
    data: TabData = tab_data(current, previous, min_impressions, rules)

    trends, top, drops, grouped, findings = st.tabs(
        ["Trends", "Top Pages", "CTR Drops", "Keyword Groups", "Insights"]
    )
    with trends:
        _trends(data.daily)
    with top:
        _top_pages(data.top_pages)
    with drops:
        _drops(data.page_drops, data.query_drops)
    with grouped:
        _groups(data.groups)
    with findings:
        # Plain text: page addresses come from uploads and must not be read as Markdown.
        for finding in data.findings:
            st.text(finding)
