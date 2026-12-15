"""Where the movie app keeps a viewer's ratings (Sprint 3 T5).

* Account: ratings are saved in the database and loaded again after the next login.
* Guest:   ratings live only in st.session_state and are never saved.

Pages call `load_viewer_ratings()` once at the top and `record_rating()` when a star
rating changes; `st.session_state.movie_ratings` always holds the current viewer's ratings.
`latest_viewer_ratings()` re-reads an account's ratings from the database (used by the
recommendation refresh, S3 T16).
"""
import streamlit as st

from app.auth import get_viewer, is_guest
from src.storage.ratings import get_ratings, save_rating

LOADED_FOR_KEY = "ratings_loaded_for"


def load_viewer_ratings(viewer=None, session=None) -> dict:
    """Make sure session["movie_ratings"] holds this viewer's ratings and return them."""
    viewer = viewer if viewer is not None else get_viewer()
    session = session if session is not None else st.session_state

    if viewer and not is_guest(viewer):
        loaded_for = session.get(LOADED_FOR_KEY)
        if loaded_for != viewer["user_id"] or "movie_ratings" not in session:
            session["movie_ratings"] = get_ratings(viewer["user_id"])
            session[LOADED_FOR_KEY] = viewer["user_id"]
    else:
        session.pop(LOADED_FOR_KEY, None)
        session.setdefault("movie_ratings", {})
    return session["movie_ratings"]


def record_rating(movie_id: int, rating: int, known_movie_ids=None, viewer=None, session=None) -> None:
    """Remember a rating; for an account also save it in the database (only if it changed)."""
    viewer = viewer if viewer is not None else get_viewer()
    session = session if session is not None else st.session_state
    ratings = session.setdefault("movie_ratings", {})

    if ratings.get(movie_id) == rating:
        return
    if viewer and not is_guest(viewer):
        save_rating(viewer["user_id"], movie_id, rating, known_movie_ids)
    # move the movie to the end, so the dict stays in "last rated" order (S3 T10)
    ratings.pop(movie_id, None)
    ratings[movie_id] = rating


def latest_viewer_ratings(viewer=None, session=None) -> dict:
    """The viewer's ratings as they are right now: re-read from the database for an account
    (it may have rated in another session), the session ratings for a guest."""
    viewer = viewer if viewer is not None else get_viewer()
    session = session if session is not None else st.session_state

    if viewer and not is_guest(viewer):
        session["movie_ratings"] = get_ratings(viewer["user_id"])
        session[LOADED_FOR_KEY] = viewer["user_id"]
        return session["movie_ratings"]
    return session.setdefault("movie_ratings", {})
