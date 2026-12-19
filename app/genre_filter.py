"""The genre filter control shared by all movie pages (Sprint 3 T12).

The rules themselves are in src/data/movie_filters.py so they can be tested without Streamlit.
"""
import streamlit as st

LABEL = "Filter by genre"


def genre_select(options: list[str], key: str, label_visibility: str = "visible") -> list[str]:
    """Multi-select of the genres in the current list; returns the selected genres.

    A genre selected earlier that is no longer in this list (e.g. after a refresh or a new
    rating) is dropped, so the widget never holds a choice it cannot show.
    """
    selected = st.session_state.get(key)
    if selected is not None:
        kept = [genre for genre in selected if genre in options]
        if kept != list(selected):
            st.session_state[key] = kept

    return st.multiselect(
        LABEL,
        options,
        key=key,
        placeholder="All genres",
        label_visibility=label_visibility,
        help="Show movies that have any of the selected genres",
    )
