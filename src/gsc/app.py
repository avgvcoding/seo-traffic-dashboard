"""SEO traffic dashboard. Run with: gsc-dashboard"""

import streamlit as st

from gsc.load import LoadError
from gsc.service import load_periods, load_sample, warnings_for
from gsc.ui.password import require_password
from gsc.ui.sidebar import render_sidebar
from gsc.ui.tabs import render_cards, render_tabs


def main() -> None:
    st.set_page_config(page_title="SEO Traffic Dashboard", layout="wide")
    st.title("SEO Traffic Dashboard")
    require_password()
    settings = render_sidebar()

    if settings.use_sample:
        st.info("Showing sample data for a made-up plant shop, not a real site.")
    elif not (settings.current and settings.previous):
        st.info("Upload both the current and the previous period in the sidebar.")
        st.stop()

    try:
        current, previous = (
            load_sample()
            if settings.use_sample
            else load_periods(settings.current, settings.previous)
        )
    except LoadError as error:
        st.error(str(error))
        st.stop()

    for warning in warnings_for(current, previous):
        st.warning(warning)

    render_cards(current, previous)
    render_tabs(current, previous, settings.min_impressions, settings.rules)


# Streamlit runs a script as __main__; the root app.py imports and calls main() itself.
if __name__ == "__main__":
    main()
