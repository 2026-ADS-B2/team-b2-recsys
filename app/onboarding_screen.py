"""First-use rating screen (Sprint 3 T14).

A new viewer (account or guest) first sees the genre-balanced onboarding movies (S3 T9),
followed by the rest of the catalog, so any movie can be found. The viewer browses with
title search, genre/year filters (S3 T11-T13), sorting and pages, and rates with the
shared card stars (S3 T8). Continue stays disabled until at
least five distinct movies are rated.

Continue marks onboarding as done for this session and opens the app. Saving the
"onboarding done" state for accounts, requesting the first recommendations and skipping
onboarding for returning accounts are S3 T15 (see `finish_onboarding`).
"""
import streamlit as st

from app.genre_filter import genre_select
from app.movie_card import render_movie_grid
from app.year_filter import year_select
from src.data.movie_filters import available_genres, available_years, filter_movies
from src.data.onboarding import (
    MIN_RATINGS,
    SORT_OPTIONS,
    onboarding_movies,
    onboarding_progress,
    sort_onboarding_movies,
)

COMPLETE_KEY = "onboarding_complete"
PAGE_KEY = "onboarding_page"
PAGE_SIZE = 15
WELCOME = (
    "Welcome to the Movie Recommender! First, rate at least "
    f"{MIN_RATINGS} movies so that we know what you're into!"
)


def onboarding_done() -> bool:
    return bool(st.session_state.get(COMPLETE_KEY))


def finish_onboarding() -> None:
    """Continue: leave onboarding and open the app.

    S3 T15 extends this: mark onboarding complete for accounts after the ratings are saved,
    request the first recommendations and open the Recommended page.
    """
    st.session_state[COMPLETE_KEY] = True


def render_onboarding(catalog) -> None:
    """Draw the onboarding screen for the current viewer."""
    known_movie_ids = set(catalog["movie_id"])
    selection = onboarding_movies(catalog)

    st.title("Welcome! 🎬")
    st.markdown(f"#### {WELCOME}")

    # Filled in after the cards are drawn, so the count includes a star clicked in this run.
    progress_area = st.container()

    search_query = st.text_input("Search by title", key="onboarding_title_search")
    genre_col, year_col, sort_col = st.columns([2.5, 1.3, 1.6])
    with genre_col:
        selected_genres = genre_select(available_genres(selection["genres"]), key="onboarding_genres")
    with year_col:
        selected_year = year_select(available_years(selection["year"]), key="onboarding_year")
    with sort_col:
        sort_by = st.selectbox("Sort by", SORT_OPTIONS, key="onboarding_sort")

    movies = sort_onboarding_movies(
        filter_movies(selection, search_query, selected_genres, selected_year), sort_by
    )

    current_filters = (search_query, tuple(sorted(selected_genres)), selected_year, sort_by)
    if st.session_state.get("onboarding_filters") != current_filters:
        st.session_state.onboarding_filters = current_filters
        st.session_state[PAGE_KEY] = 1

    total_pages = max(1, (len(movies) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(max(st.session_state.get(PAGE_KEY, 1), 1), total_pages)
    st.session_state[PAGE_KEY] = page
    page_movies = movies.iloc[(page - 1) * PAGE_SIZE : page * PAGE_SIZE]

    if movies.empty:
        st.info("No movies match your search, genre and year filters. Try changing or clearing them.")
    else:
        picks = int(selection["onboarding_pick"].sum())
        st.caption(
            f"{len(movies):,} movie{'' if len(movies) == 1 else 's'} · page {page} of {total_pages:,}"
            + (f" · the first {picks} are popular picks from every genre"
               if sort_by == SORT_OPTIONS[0] and len(movies) == len(selection) else "")
        )
        render_movie_grid(page_movies, known_movie_ids)

        _, previous_col, page_col, next_col, _ = st.columns([5, 1, 2, 1, 5])
        if previous_col.button("Previous", key="onboarding_previous", disabled=page == 1):
            st.session_state[PAGE_KEY] = page - 1
            st.rerun()
        page_col.write(f"Page {page} of {total_pages}")
        if next_col.button("Next", key="onboarding_next", disabled=page == total_pages):
            st.session_state[PAGE_KEY] = page + 1
            st.rerun()

    rated, can_continue = onboarding_progress(st.session_state.get("movie_ratings", {}))
    with progress_area:
        text_col, button_col = st.columns([4, 1], vertical_alignment="center")
        text_col.progress(
            min(rated, MIN_RATINGS) / MIN_RATINGS,
            text=f"{rated} of {MIN_RATINGS} movies rated"
            + ("" if can_continue else f" · rate {MIN_RATINGS - rated} more to continue"),
        )
        if button_col.button(
            "Continue",
            key="onboarding_continue",
            type="primary",
            width="stretch",
            disabled=not can_continue,
        ):
            finish_onboarding()
            st.rerun()
