import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.auth import require_viewer
from app.brand import BRAND_NAME
from app.movie_card import RATING_ERROR, RATING_ERROR_KEY
from app.onboarding_screen import (
    FIRST_RECOMMENDATIONS_KEY,
    onboarding_done,
    render_onboarding,
)
from app.ratings_state import load_viewer_ratings
from app.refresh import refresh_recommendations
from app.scroll import scroll_to_top_once_per_viewer
from app.styles import apply_global_styles
from app.topbar import render_topbar
from src.data.catalog import load_catalog
from src.storage.database import init_db

FAVICON = Path(__file__).resolve().parent / "assets" / "favicon.png"   # terracotta map pin (visible on dark tabs)
st.set_page_config(page_title=f"{BRAND_NAME} | Movie recommender", page_icon=str(FAVICON), layout="wide")
apply_global_styles()

@st.cache_resource
def setup_database():
    """Create the user/rating database once per app process (S3 T1)."""
    return init_db()


setup_database()

# S3 T3: show the log in / register screen until the viewer has logged in.
# `viewer` is {"type": "account", "user_id", "username"}.
viewer = require_viewer()
scroll_to_top_once_per_viewer(viewer)     # the sign-in screen was scrolled down: open the next one at its title


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

# S3 T5: an account's saved ratings are loaded from the database; a guest starts empty.
load_viewer_ratings(viewer)

# S3 T14: a new viewer rates at least five movies before using the app.
# The onboarding screen is the only page until Continue (no page navigation yet).
if not onboarding_done():
    render_topbar(viewer)
    if st.session_state.pop(RATING_ERROR_KEY, False):
        st.error(RATING_ERROR)
    st.navigation(
        [st.Page(lambda: render_onboarding(catalog), title="Welcome", url_path="welcome")],
        position="hidden",
    ).run()
    st.stop()

if not st.session_state.pop("_keep_recommendation_error_once", False):
    st.session_state.pop("recommendation_error_message", None)

# S3 T17: the three pages are the top navigation bar (like a streaming service).
selected_page = st.navigation(
    [
        st.Page("views/recommended.py", title="Recommended", default=True),
        st.Page("views/popular_movies.py", title="Popular movies"),
        st.Page("views/logged_movies.py", title="Rated by you"),
    ],
    position="top",
)

# S3 T15: right after onboarding, request the first recommendations and open Recommended
# (or Popular movies with a warning if the service is down).
if st.session_state.pop(FIRST_RECOMMENDATIONS_KEY, False):
    refresh_recommendations(catalog)

render_topbar(viewer)

# An account that logs in again opens straight on a loaded Recommended page: its ratings are in the
# database, so the first recommendations are requested right away (a guest gets them after onboarding).
if not st.session_state.get("recommendations") and load_viewer_ratings(viewer):
    refresh_recommendations(catalog)

if st.session_state.pop(RATING_ERROR_KEY, False):
    st.error(RATING_ERROR)

error_message = st.session_state.get("recommendation_error_message")
if error_message:
    st.warning(error_message)

selected_page.run()
