import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.genre_filter import genre_select
from app.movie_card import render_movie_grid
from app.ratings_state import load_viewer_ratings
from app.year_filter import year_select
from src.data.catalog import load_catalog
from src.data.movie_filters import available_genres, available_years, filter_movies


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

# S3 T5: account ratings come from the database, guest ratings from the session.
load_viewer_ratings()
known_movie_ids = set(catalog["movie_id"])

st.title("Popular movies")

st.subheader("Browse movies")

search_query = st.text_input("Search by title", key="popular_title_search")

# S3 T12/T13: shared genre (any selected) and year filters, after the title search
genre_col, year_col = st.columns([3, 1])
with genre_col:
    selected_genres = genre_select(available_genres(catalog["genres"]), key="popular_genres")
with year_col:
    selected_year = year_select(available_years(catalog["year"]), key="popular_year")

filtered_catalog = filter_movies(catalog, search_query, selected_genres, selected_year)

st.caption(f"{len(filtered_catalog):,} movies match")

page_size = 15

if "movie_page" not in st.session_state:
    st.session_state.movie_page = 1

current_filters = (search_query, tuple(sorted(selected_genres)), selected_year)
if st.session_state.get("movie_filters") != current_filters:
    st.session_state.movie_filters = current_filters
    st.session_state.movie_page = 1

total_pages = max(
    1,
    (len(filtered_catalog) + page_size - 1) // page_size,
)
st.session_state.movie_page = min(st.session_state.movie_page, total_pages)


page_start = (st.session_state.movie_page - 1) * page_size
page_movies = filtered_catalog.iloc[page_start : page_start + page_size]

if page_movies.empty:
    st.info("No movies match your search, genre and year filters. Try changing or clearing them.")
else:
    # S3 T8: the shared movie card
    render_movie_grid(page_movies, known_movie_ids)

ratings_payload = [
    {"movie_id": movie_id, "rating": rating}
    for movie_id, rating in sorted(st.session_state.movie_ratings.items())
]

_, previous_col, page_col, next_col, _ = st.columns([5, 1, 2, 1, 5])

if previous_col.button(
    "Previous",
    disabled=st.session_state.movie_page == 1,
):
    st.session_state.movie_page -= 1
    st.rerun()

page_col.write(f"Page {st.session_state.movie_page} of {total_pages}")

if next_col.button(
    "Next",
    disabled=st.session_state.movie_page == total_pages,
):
    st.session_state.movie_page += 1
    st.rerun()
