"""Sidebar inputs: data source, impression threshold and keyword words."""

from dataclasses import dataclass

import streamlit as st

from gsc.groups import DEFAULT_RULES


@dataclass
class Settings:
    use_sample: bool
    current: list[tuple[str, bytes]]
    previous: list[tuple[str, bytes]]
    min_impressions: int
    rules: dict[str, list[str]]


def parse_words(text: str) -> list[str]:
    """Split comma-separated words, dropping blanks (a blank word would match every query)."""
    return [word.strip() for word in text.split(",") if word.strip()]


def _uploader(label: str) -> list[tuple[str, bytes]]:
    files = st.file_uploader(label, type=["zip", "csv"], accept_multiple_files=True)
    return [(file.name, file.getvalue()) for file in files or []]


def render_sidebar() -> Settings:
    """Draw the sidebar and return what was chosen."""
    with st.sidebar:
        use_sample = st.checkbox("Use sample data", value=True)
        st.caption("Upload one export zip, or Chart.csv, Queries.csv and Pages.csv, per period.")
        current = _uploader("Current period")
        previous = _uploader("Previous period")
        min_impressions = st.number_input(
            "Minimum impressions (CTR drops)", min_value=0, value=100, step=10
        )
        st.subheader("Keyword groups")
        st.caption("Comma-separated words or phrases. The first matching group wins.")
        rules = {
            group: parse_words(st.text_input(f"{group} words", value=", ".join(words)))
            for group, words in DEFAULT_RULES.items()
        }
    return Settings(use_sample, current, previous, int(min_impressions), rules)
