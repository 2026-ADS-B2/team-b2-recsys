import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.logged_movies import rated_movies
from app.movie_card import render_movie_grid
from app.ratings_state import load_viewer_ratings
from src.data.catalog import load_catalog


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

# S3 T10: only the current viewer's ratings (account: database, guest: session)
ratings = load_viewer_ratings()

st.title("Rated by you")

movies = rated_movies(catalog, ratings)

if movies.empty:
    st.info(
        "You haven't rated any movies yet. "
        "Rate some on the Popular movies page and they will show up here."
    )
else:
    st.caption(f"{len(movies)} movie{'' if len(movies) == 1 else 's'} rated · most recent first · change the stars to update a rating")
    # S3 T8 shared cards; the stars show and edit your saved rating
    render_movie_grid(movies, set(catalog["movie_id"]), key_prefix="logged_")
