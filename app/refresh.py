"""The "refresh recommendations" action of the movie app (Sprint 3 T16).

Used by the "Update recommendations" button of the top bar (app/topbar.py) and the Refresh button on the Recommended page.
It reads the viewer's latest ratings, asks the API for new recommendations and replaces the
old list. If the API is unavailable it keeps the existing fallback: popular movies the viewer
has not rated, with a warning, on the Popular movies page.
"""
import streamlit as st

from app.ratings_state import latest_viewer_ratings
from app.recommendations import build_recommendations

FALLBACK_MESSAGE = "The recommendation service is currently unavailable. Enjoy our popular catalog!"


def refresh_recommendations(catalog) -> None:
    """Replace st.session_state.recommendations with a fresh result and open the right page."""
    st.session_state.pop("recommendation_error_message", None)
    ratings = latest_viewer_ratings()

    if ratings:
        with st.spinner("Finding movies you might like..."):
            result = build_recommendations(ratings, catalog)
        st.session_state.recommendations = result
        st.session_state.recommended_page = 1

        if result["fallback"]:
            st.session_state["recommendation_error_message"] = FALLBACK_MESSAGE
            st.session_state["_keep_recommendation_error_once"] = True
            st.session_state.pop("scroll_recommended_to_top", None)
            st.switch_page("views/popular_movies.py")

    st.session_state["scroll_recommended_to_top"] = True
    st.switch_page("views/recommended.py")
