import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.details_nav import DetailsNav
from app.filter_bar import render_filter_bar
from app.logged_movies import rated_movies
from app.movie_card import render_movie_grid
from app.page_header import page_header
from app.pager import render_pager
from app.ratings_state import load_viewer_ratings
from src.data.catalog import load_catalog
from src.data.movie_filters import available_genres, available_years, filter_movies


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

# S3 T10: only the current viewer's ratings (account: database, guest: session)
ratings = load_viewer_ratings()

movies = rated_movies(catalog, ratings)

page_header(
    "Rated by you",
    eyebrow="Your diary",
    lede="Every movie you have rated, the latest first. Change the stars to update a rating.",
)

# S3 T12/T13: only the genres and years of the movies this viewer rated
filters = render_filter_bar(
    "logged",
    available_genres(movies["genres"]),
    available_years(movies["year"]),
)
filtered_movies = filter_movies(movies, filters.query, filters.genres, filters.year)

page_size = 15

if "logged_page" not in st.session_state:
    st.session_state.logged_page = 1

if st.session_state.get("logged_filter") != filters.signature:
    st.session_state.logged_filter = filters.signature
    st.session_state.logged_page = 1

total_pages = max(
    1,
    (len(filtered_movies) + page_size - 1) // page_size,
)
st.session_state.logged_page = min(st.session_state.logged_page, total_pages)

page_start = (st.session_state.logged_page - 1) * page_size
page_movies = filtered_movies.iloc[page_start : page_start + page_size]

if movies.empty:
    st.info(
        "You haven't rated any movies yet. "
        "Rate some on the Popular movies page and they will show up here."
    )
elif filtered_movies.empty:
    st.info("No rated movies match your search, genre and year filters. Try changing or clearing them.")
else:
    with st.container(key="list_logged"):     # no look of its own: it only marks where the list starts
        st.caption(f"{len(filtered_movies)} movie{'' if len(filtered_movies) == 1 else 's'}")
        render_movie_grid(
            page_movies, set(catalog["movie_id"]), key_prefix="logged_",
            nav=DetailsNav(
                [int(movie_id) for movie_id in filtered_movies["movie_id"]],
                offset=page_start, wrap=False, page_key="logged_page", page_size=page_size,
            ),
            scroll_anchor=".st-key-list_logged",
        )

new_page = render_pager(
    st.session_state.logged_page, total_pages, key_prefix="logged",
    previous_key="logged_previous", next_key="logged_next",
)
if new_page != st.session_state.logged_page:
    st.session_state.logged_page = new_page
    st.rerun()
