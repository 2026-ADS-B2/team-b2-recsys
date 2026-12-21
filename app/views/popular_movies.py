import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.card_html import rail_title_html
from app.details_nav import DetailsNav
from app.filter_bar import render_filter_bar
from app.movie_card import render_movie_grid, render_poster_rail
from app.page_header import page_header
from app.pager import render_pager
from app.ratings_state import load_viewer_ratings
from src.data.catalog import load_catalog
from src.data.movie_filters import (
    MOST_POPULAR,
    SORT_CHOICES,
    available_genres,
    available_years,
    filter_movies,
    sort_movies,
)


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

# S3 T5: account ratings come from the database, guest ratings from the session.
load_viewer_ratings()
known_movie_ids = set(catalog["movie_id"])

page_header(
    "Popular movies",
    eyebrow="The catalog",
    lede="Everything people have rated, most popular first. Click a poster for the synopsis and trailer.",
)

# S3 T11-T13 + T17: search, genre and year in one compact bar, plus a sort order
filters = render_filter_bar(
    "popular",
    available_genres(catalog["genres"]),
    available_years(catalog["year"]),
    sort_options=SORT_CHOICES,
)

filtered_catalog = sort_movies(
    filter_movies(catalog, filters.query, filters.genres, filters.year), filters.sort_by
)

page_size = 15

if "movie_page" not in st.session_state:
    st.session_state.movie_page = 1

if st.session_state.get("movie_filters") != filters.signature:
    st.session_state.movie_filters = filters.signature
    st.session_state.movie_page = 1

total_pages = max(
    1,
    (len(filtered_catalog) + page_size - 1) // page_size,
)
st.session_state.movie_page = min(st.session_state.movie_page, total_pages)

# a carousel of the all-time favourites, only while nothing narrows the list down
if not filters.active and filters.sort_by == MOST_POPULAR and st.session_state.movie_page == 1:
    render_poster_rail(
        filtered_catalog.head(10),
        "Trending now",
        key_prefix="trend_",
        known_movie_ids=known_movie_ids,
        caption="the 10 most rated movies",
    )

page_start = (st.session_state.movie_page - 1) * page_size
page_movies = filtered_catalog.iloc[page_start : page_start + page_size]

with st.container(key="bandb_browse"):
    st.markdown(rail_title_html("Browse all"), unsafe_allow_html=True)
    st.caption(f"{len(filtered_catalog):,} movies match")

    if page_movies.empty:
        st.info("No movies match your search, genre and year filters. Try changing or clearing them.")
    else:
        # S3 T8: the shared movie card. The details window can go on through the whole list (not just this
        # page) and stops at its last movie; the page behind follows it.
        render_movie_grid(
            page_movies, known_movie_ids,
            nav=DetailsNav(
                [int(movie_id) for movie_id in filtered_catalog["movie_id"]],
                offset=page_start, wrap=False, page_key="movie_page", page_size=page_size,
            ),
            scroll_anchor=".st-key-bandb_browse",
        )


new_page = render_pager(st.session_state.movie_page, total_pages, key_prefix="popular")
if new_page != st.session_state.movie_page:
    st.session_state.movie_page = new_page
    st.rerun()
