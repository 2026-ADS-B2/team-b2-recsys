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
from src.storage.ratings import delete_rating, get_ratings, save_rating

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


def remove_rating(movie_id: int, viewer=None, session=None) -> None:
    """Forget a rating (the viewer clicked the selected star again); for an account also delete it from the database."""
    viewer = viewer if viewer is not None else get_viewer()
    session = session if session is not None else st.session_state
    ratings = session.setdefault("movie_ratings", {})

    if viewer and not is_guest(viewer):
        delete_rating(viewer["user_id"], movie_id)
    ratings.pop(movie_id, None)


def apply_star_change(movie_id: int, stars, known_movie_ids=None, viewer=None, session=None) -> bool:
    """A star widget changed: `stars` is what st.feedback holds (0-4), or None when the selected star
    was clicked again. Saves or removes the rating; returns False if that failed (the stars then go back
    to the saved rating by themselves, see `show_saved_stars`)."""
    session = session if session is not None else st.session_state
    try:
        if stars is None:
            remove_rating(movie_id, viewer=viewer, session=session)
        else:
            record_rating(movie_id, int(stars) + 1, known_movie_ids, viewer=viewer, session=session)
    except Exception:  # database problem: the caller tells the viewer  # noqa: BLE001
        return False
    return True


def show_saved_stars(widget_key: str, movie_id: int, session=None) -> int | None:
    """Make the star widget `widget_key` show the saved rating of `movie_id`; call it right before st.feedback.

    The widget keeps ONE fixed key for the whole session. On every run its value is set from the saved
    ratings, so it can never show (or send back) an old value: after a rating changed in the details window,
    after a failed save, or after the rating was removed somewhere else. A widget that keeps its key is the
    same element on screen, so Streamlit has no old copy to leave behind (a changing key left duplicated
    stars). Returns the stars shown (0-4), or None for no stars."""
    session = session if session is not None else st.session_state
    saved = session.get("movie_ratings", {}).get(movie_id)
    shown = saved - 1 if saved else None
    # Always assign, even when the value looks equal: after the viewer changed page the widget is created
    # again from scratch, and a value that merely "was already there" is not sent to the browser, so the
    # stars came back empty. An explicit assignment is always sent (allowed: the widget is not drawn yet).
    if shown is not None or widget_key in session:      # an unrated movie with no value yet needs nothing
        session[widget_key] = shown
    return shown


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
