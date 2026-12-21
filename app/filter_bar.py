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
from app.scroll import scroll_to_element
from app.year_filter import year_select


class Filters(NamedTuple):
    query: str
    genres: list[str]
    year: "frozenset | int | tuple[int, int] | None"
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
    st.session_state[f"{prefix}_year"] = []


def render_filter_bar(
    prefix: str,
    genre_options: list[str],
    year_options: list[int],
    sort_options: list[str] | None = None,
) -> Filters:
    """Draw the bar and return the current values (see `Filters`)."""
    sort_by = None
    # The key is gone when the viewer comes back from another page (Streamlit forgets widgets that were not
    # drawn), so that counts as a first draw and does not scroll.
    first_draw = f"{prefix}_title_search" not in st.session_state
    with st.container(key=f"filterbar_{prefix}"):
        widths = [3.0, 3.0, 2.3] + ([1.8] if sort_options else []) + [1.1]
        # "top": when several chosen genres wrap onto more lines the box grows downwards; with "center" the
        # search box, the year box and the Clear button slid down with it and the bar looked broken
        columns = st.columns(widths, vertical_alignment="top")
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

    # Changing a filter changes what is under the bar (the banner and carousels above or below it come and
    # go, the list gets shorter or longer), and the browser then leaves the page at a random height.
    # Keep the bar itself where the viewer is looking: right under the top bar.
    signature_key = f"_filterbar_signature_{prefix}"
    changed = not first_draw and st.session_state.get(signature_key) != filters.signature
    st.session_state[signature_key] = filters.signature
    scroll_to_element(
        f".st-key-filterbar_{prefix}" if changed else None, key="scrolljs_filter", only_if_hidden=True
    )
    return filters
