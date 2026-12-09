import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.auth import require_viewer
from app.ratings_state import load_viewer_ratings
from app.recommendations import (
    N_RECOMMENDATIONS,
    RecommendationError,
    fetch_recommendations,
    popular_fallback,
)
from src.data.catalog import load_catalog
from src.storage.database import init_db

st.set_page_config(page_title="Movie Recommender", layout="wide")


@st.cache_resource
def setup_database():
    """Create the user/rating database once per app process (S3 T1)."""
    return init_db()


setup_database()

# S3 T3: show the log in / register screen until the viewer has logged in.
# `viewer` is {"type": "account", "user_id", "username"}.
viewer = require_viewer()


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

# S3 T5: an account's saved ratings are loaded from the database; a guest starts empty.
load_viewer_ratings(viewer)

if not st.session_state.pop("_keep_recommendation_error_once", False):
    st.session_state.pop("recommendation_error_message", None)

ratings_payload = [
    {"movie_id": movie_id, "rating": rating}
    for movie_id, rating in sorted(st.session_state.movie_ratings.items())
]

selected_page = st.navigation(
    [
        st.Page("pages/recommended.py", title="Recommended", default=True),
        st.Page("pages/popular_movies.py", title="Popular movies"),
        st.Page("pages/logged_movies.py", title="Rated by you"),
    ],
    position="sidebar",
)

if st.sidebar.button(
    "Update recommendations",
    key="update_recommendations",
    width="stretch",
):
    st.session_state.pop("recommendation_error_message", None)

    if ratings_payload:
        try:
            with st.spinner("Finding movies you might like..."):
                items = fetch_recommendations(
                    ratings_payload,
                    n=N_RECOMMENDATIONS,
                )
            st.session_state.recommendations = {
                "items": items,
                "fallback": False,
            }
            st.session_state.recommended_page = 1
        except RecommendationError:
            items = popular_fallback(
                catalog,
                [rating["movie_id"] for rating in ratings_payload],
                n=N_RECOMMENDATIONS,
            )
            st.session_state.recommendations = {
                "items": items,
                "fallback": True,
            }
            st.session_state["recommendation_error_message"] = (
                "The recommendation service is currently unavailable. "
                "Enjoy our popular catalog!"
            )
            st.session_state["_keep_recommendation_error_once"] = True
            st.session_state.pop("scroll_recommended_to_top", None)
            st.switch_page("pages/popular_movies.py")

    st.session_state["scroll_recommended_to_top"] = True
    st.switch_page("pages/recommended.py")

error_message = st.session_state.get("recommendation_error_message")
if error_message:
    st.sidebar.warning(error_message)



selected_page.run()