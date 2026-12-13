import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.auth import require_viewer
from app.ratings_state import load_viewer_ratings
from app.refresh import refresh_recommendations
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

selected_page = st.navigation(
    [
        st.Page("pages/recommended.py", title="Recommended", default=True),
        st.Page("pages/popular_movies.py", title="Popular movies"),
        st.Page("pages/logged_movies.py", title="Rated by you"),
    ],
    position="sidebar",
)

# S3 T16: refresh from the viewer's latest ratings (also on the Recommended page).
if st.sidebar.button(
    "Update recommendations",
    key="update_recommendations",
    width="stretch",
):
    refresh_recommendations(catalog)

error_message = st.session_state.get("recommendation_error_message")
if error_message:
    st.sidebar.warning(error_message)



selected_page.run()