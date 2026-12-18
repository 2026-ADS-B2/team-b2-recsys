import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.genre_filter import genre_select
from app.logged_movies import rated_movies
from app.movie_card import render_movie_grid
from app.ratings_state import load_viewer_ratings
from app.year_filter import year_select
from src.data.catalog import load_catalog
from src.data.movie_filters import available_genres, available_years, filter_movies


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

# S3 T10: only the current viewer's ratings (account: database, guest: session)
ratings = load_viewer_ratings()

st.title("Rated by you")

movies = rated_movies(catalog, ratings)

search_query = st.text_input("Search by title", key="logged_title_search")
# S3 T12/T13: only the genres and years of the movies this viewer rated
genre_col, year_col = st.columns([3, 1])
with genre_col:
    selected_genres = genre_select(available_genres(movies["genres"]), key="logged_genres")
with year_col:
    selected_year = year_select(available_years(movies["year"]), key="logged_year")
filtered_movies = filter_movies(movies, search_query, selected_genres, selected_year)

page_size = 15

if "logged_page" not in st.session_state:
    st.session_state.logged_page = 1

current_filters = (search_query, tuple(sorted(selected_genres)), selected_year)
if st.session_state.get("logged_filter") != current_filters:
    st.session_state.logged_filter = current_filters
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
    st.caption(
        f"{len(filtered_movies)} movie"
        f"{'' if len(filtered_movies) == 1 else 's'} match · "
        "most recent first · change the stars to update a rating"
    )
    render_movie_grid(page_movies, set(catalog["movie_id"]), key_prefix="logged_")

_, previous_col, page_col, next_col, _ = st.columns([5, 1, 2, 1, 5])

if previous_col.button(
    "Previous",
    key="logged_previous",
    disabled=st.session_state.logged_page == 1,
):
    st.session_state.logged_page -= 1
    st.rerun()

page_col.write(f"Page {st.session_state.logged_page} of {total_pages}")

if next_col.button(
    "Next",
    key="logged_next",
    disabled=st.session_state.logged_page == total_pages,
):
    st.session_state.logged_page += 1
    st.rerun()