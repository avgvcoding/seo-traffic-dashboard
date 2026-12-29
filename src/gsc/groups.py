"""Group search queries with simple word rules."""

import re

import pandas as pd

DEFAULT_RULES: dict[str, list[str]] = {
    "brand": ["greenleaf"],
    "price": ["price", "cost", "cheap", "buy"],
    "how-to": ["how to", "how do", "guide"],
    "near me": ["near me", "nearby"],
}


def classify(query: str, rules: dict[str, list[str]] = DEFAULT_RULES) -> str:
    """Return the first group with a word or phrase in the query, else "other"."""
    for group, words in rules.items():
        if any(re.search(rf"\b{re.escape(word)}\b", query, re.IGNORECASE) for word in words):
            return group
    return "other"


def group_queries(
    queries: pd.DataFrame, rules: dict[str, list[str]] = DEFAULT_RULES
) -> pd.DataFrame:
    """Total queries, clicks, impressions and CTR (a fraction) per group."""
    groups = queries["query"].map(lambda query: classify(query, rules))
    totals = (
        queries.assign(group=groups)
        .groupby("group", as_index=False)
        .agg(
            queries=("query", "size"),
            clicks=("clicks", "sum"),
            impressions=("impressions", "sum"),
        )
    )
    totals["ctr"] = (totals["clicks"] / totals["impressions"]).fillna(0.0)
    return totals.sort_values("clicks", ascending=False, ignore_index=True)
