import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.auth import require_viewer
from app.onboarding_screen import (
    FIRST_RECOMMENDATIONS_KEY,
    onboarding_done,
    render_onboarding,
)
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

# S3 T14: a new viewer rates at least five movies before using the app.
# The onboarding screen is the only page until Continue (no page navigation yet).
if not onboarding_done():
    st.navigation(
        [st.Page(lambda: render_onboarding(catalog), title="Welcome", url_path="welcome")],
        position="hidden",
    ).run()
    st.stop()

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

# S3 T15: right after onboarding, request the first recommendations and open Recommended
# (or Popular movies with a warning if the service is down).
if st.session_state.pop(FIRST_RECOMMENDATIONS_KEY, False):
    refresh_recommendations(catalog)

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