"""The compact filter bar above every movie list (Sprint 3 T17).

One row: title search, genres, year and (where it makes sense) sort order, plus a "Clear" button
that appears when a filter is active. The rules themselves are in `src/data/movie_filters.py`;
this module only draws the controls and gives back their values.

Widget keys keep the names the pages always had: `<prefix>_title_search`, `<prefix>_genres`,
`<prefix>_year` and `<prefix>_sort`.
"""
from typing import NamedTuple

import streamlit as st

from app.genre_filter import genre_select
from app.year_filter import ALL_YEARS, year_select


class Filters(NamedTuple):
    query: str
    genres: list[str]
    year: int | None
    sort_by: str | None

    @property
    def active(self) -> bool:
        return bool(self.query.strip() or self.genres or self.year is not None)

    @property
    def signature(self) -> tuple:
        """Changes whenever any control changes: pages use it to go back to page 1."""
        return (self.query, tuple(sorted(self.genres)), self.year, self.sort_by)


def _clear(prefix: str) -> None:
    st.session_state[f"{prefix}_title_search"] = ""
    st.session_state[f"{prefix}_genres"] = []
    st.session_state[f"{prefix}_year"] = ALL_YEARS


def render_filter_bar(
    prefix: str,
    genre_options: list[str],
    year_options: list[int],
    sort_options: list[str] | None = None,
) -> Filters:
    """Draw the bar and return the current values (see `Filters`)."""
    sort_by = None
    with st.container(key=f"filterbar_{prefix}"):
        widths = [3.2, 3.2, 1.4] + ([1.8] if sort_options else []) + [1.1]
        columns = st.columns(widths, vertical_alignment="bottom")
        query = columns[0].text_input(
            "Search by title",
            key=f"{prefix}_title_search",
            placeholder="Search by title",
            label_visibility="collapsed",
        )
        with columns[1]:
            genres = genre_select(genre_options, key=f"{prefix}_genres", label_visibility="collapsed")
        with columns[2]:
            year = year_select(year_options, key=f"{prefix}_year", label_visibility="collapsed")
        if sort_options:
            sort_by = columns[3].selectbox(
                "Sort by", sort_options, key=f"{prefix}_sort", label_visibility="collapsed",
                help="Sort order",
            )
        filters = Filters(query, genres, year, sort_by)
        columns[-1].button(
            "Clear",
            key=f"{prefix}_clear_filters",
            icon=":material/filter_alt_off:",
            on_click=_clear,
            args=(prefix,),
            disabled=not filters.active,
            width="stretch",
            help="Remove the search, genre and year filters",
        )
    return filters
