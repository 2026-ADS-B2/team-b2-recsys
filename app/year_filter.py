
"""The release-year filter control shared by all movie pages (Sprint 3 T13).

The rules are in src/data/movie_filters.py. The year is the dataset's year field,
so the control says "Year", not a release date.
"""
import streamlit as st

LABEL = "Year"
ALL_YEARS = "All years"


def year_select(
    options: list[int],
    key: str,
    label_visibility: str = "visible",
) -> int | None:
    """Single choice of one year from the current list; returns it, or None for all years.

    "All years" (the first choice) clears the filter. A year selected earlier that is no
    longer in this list is reset to "All years", so the widget never holds a choice it
    cannot show.
    """
    choices = [ALL_YEARS, *options]
    if st.session_state.get(key, ALL_YEARS) not in choices:
        st.session_state[key] = ALL_YEARS

    selected = st.selectbox(
        LABEL,
        choices,
        key=key,
        help="Show only movies from this year (the year in the dataset). "
        "Movies with an unknown year are hidden while a year is selected.",
        label_visibility=label_visibility,
    )
    return None if selected == ALL_YEARS else int(selected)
