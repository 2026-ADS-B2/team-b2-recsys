"""The release-year filter control shared by all movie pages (Sprint 3 T13).

The rules are in src/data/movie_filters.py. The year is the dataset's year field, so the control says
"Year", not a release date. Like the genre filter it is a multi-select you can type in: choose decades
(1950s, 1960s... 2010s) and / or single years, as many as you like; a movie shows if it fits any of them.
"""
import streamlit as st

from src.data.movie_filters import available_decades, decade_of

LABEL = "Year"
PLACEHOLDER = "All years"


def decade_label(start: int) -> str:
    return f"{start}s"


def year_options(years: list[int]) -> list[str]:
    """The choices: the decades with movies (newest first), then the single years (newest first)."""
    return [*(decade_label(start) for start in available_decades(years)), *(str(year) for year in years)]


def parse_choice(choice: str) -> "int | tuple[int, int]":
    """"1990s" -> (1990, 1999); "1994" -> 1994."""
    return decade_of(int(choice[:-1])) if choice.endswith("s") else int(choice)


def year_select(options: list[int], key: str, label_visibility: str = "visible") -> "frozenset | None":
    """Multi-select of decades and years of the current list; type to search (e.g. "199" or "1960s").

    Returns None when nothing is chosen (all years), otherwise a frozenset of the chosen years (int) and
    decades ((first_year, last_year)). A choice made earlier that is no longer in this list is dropped, so
    the widget never holds a choice it cannot show.
    """
    choices = year_options(options)
    selected = st.session_state.get(key)
    if selected is not None:
        kept = [choice for choice in selected if choice in choices]
        if kept != list(selected):
            st.session_state[key] = kept

    chosen = st.multiselect(
        LABEL,
        choices,
        key=key,
        placeholder=PLACEHOLDER,
        label_visibility=label_visibility,
        help="Show only movies from the chosen decades (1950s, 1960s... 2010s) or years; you can pick "
        "several and type to search. Movies with an unknown year are hidden while something is chosen.",
    )
    return frozenset(parse_choice(choice) for choice in chosen) if chosen else None
