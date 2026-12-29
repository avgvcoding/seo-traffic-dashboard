"""Password prompt that counts wrong attempts in the browser session."""

import os

import streamlit as st

from gsc.auth import MAX_ATTEMPTS, check_password


def _count_wrong(expected: str) -> None:
    given = st.session_state["password"]
    if given and not check_password(given, expected):
        st.session_state["wrong_attempts"] = st.session_state.get("wrong_attempts", 0) + 1


def require_password() -> None:
    """Stop the page unless DASHBOARD_PASSWORD is unset or has been typed correctly."""
    expected = os.environ.get("DASHBOARD_PASSWORD", "")
    if not expected:
        return
    if st.session_state.get("wrong_attempts", 0) >= MAX_ATTEMPTS:
        st.error("Too many wrong passwords. Reload the page to try again.")
        st.stop()
    given = st.text_input(
        "Password", type="password", key="password", on_change=_count_wrong, args=(expected,)
    )
    if not check_password(given, expected):
        if given:
            st.error("Wrong password.")
        st.stop()
