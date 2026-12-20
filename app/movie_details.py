"""The movie details window (Sprint 3 T17).

Clicking a poster (or a banner button) opens an `st.dialog` on the same page: big poster, title, year,
runtime, genre chips, synopsis, director, cast and a few more facts, ratings and the viewer's own stars,
so a movie can be rated right there. Streamlit closes it with Esc and keeps the keyboard focus inside.

Synopsis and facts come from TMDB (requested only when a movie is opened, cached); when TMDB is not
available the synopsis comes from Wikipedia. Without any of them the window shows what the catalog has.
The trailer is a "Watch on YouTube" link (a search for the trailer), never an embedded player.
"""
import os
import time
from html import escape

import streamlit as st

from app.card_html import (
    imdb_link,
    is_missing,
    meta_line,
    normalize_title,
    poster_url,
    rating_summary,
)
from app.ratings_state import record_rating
from src.data.movie_filters import movie_genres
from src.data.wikipedia import fetch_synopsis
from src.data.tmdb import (
    TOKEN_NAME,
    TmdbError,
    fetch_details,
    tmdb_id_from_url,
    token_from_env,
    youtube_search_url,
)

RETRY_AFTER_SECONDS = 60          # after a failed request, do not ask TMDB again for a minute
FAILED_KEY = "_tmdb_failed_at"
DIALOG_RATING_PREFIX = "dlg_rating_"
DIALOG_ERROR = "Your rating could not be saved. Please try again."


def tmdb_token() -> str | None:
    """The token from `.streamlit/secrets.toml` or the environment; None when there is none."""
    try:
        token = st.secrets.get(TOKEN_NAME)
    except Exception:  # no secrets file at all  # noqa: BLE001
        token = None
    return (str(token).strip() if token else "") or token_from_env(os.environ)


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def _cached_details(tmdb_id: int, token: str) -> dict:
    """Successful answers are cached for a day; an exception is never cached."""
    return fetch_details(tmdb_id, token)


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False)
def _cached_wikipedia_synopsis(title: str, year) -> str | None:
    return fetch_synopsis(title, year)


def load_synopsis(movie: dict, details: dict | None) -> tuple[str | None, str | None]:
    """(text, source): TMDB's overview when there is one, otherwise a Wikipedia introduction."""
    if details and details["overview"]:
        return details["overview"], "TMDB"
    year = None if is_missing(movie.get("year")) else int(movie["year"])
    text = _cached_wikipedia_synopsis(normalize_title(movie.get("title")), year)
    return (text, "Wikipedia") if text else (None, None)


def load_details(movie: dict) -> dict | None:
    """TMDB details for the movie, or None when they are not available (see module doc)."""
    tmdb_id = tmdb_id_from_url(movie.get("tmdb_url"))
    token = tmdb_token()
    if tmdb_id is None or not token:
        return None

    failed_at = st.session_state.setdefault(FAILED_KEY, {})
    if time.time() - failed_at.get(tmdb_id, 0) < RETRY_AFTER_SECONDS:
        return None
    try:
        return _cached_details(tmdb_id, token)
    except TmdbError:
        failed_at[tmdb_id] = time.time()
        return None


def _sync_rating(movie_id: int, known_movie_ids, card_key: str | None) -> None:
    """Stars changed inside the window: save the rating and update the card behind it."""
    key = f"{DIALOG_RATING_PREFIX}{movie_id}"
    stars = st.session_state.get(key)
    if stars is None:
        return
    try:
        record_rating(movie_id, stars + 1, known_movie_ids)
    except Exception:  # database problem: tell the viewer instead of crashing the window  # noqa: BLE001
        st.session_state["_dialog_rating_error"] = True
        return
    st.session_state.pop("_dialog_rating_error", None)
    if card_key:
        st.session_state[card_key] = stars       # the card's stars show the new value


def _facts_html(details: dict | None) -> str:
    """Director, cast and a few more facts as a label/value list; rows without data are left out."""
    if not details:
        return ""
    rows = [
        ("Directed by", ", ".join(details.get("directors", []))),
        ("Starring", ", ".join(details.get("cast", []))),
        ("Written by", ", ".join(details.get("writers", []))),
        ("Music", ", ".join(details.get("composers", []))),
        ("Country", ", ".join(details.get("countries", []))),
        ("Language", details.get("language") or ""),
        ("Budget", details.get("budget") or ""),
        ("Box office", details.get("revenue") or ""),
    ]
    items = "".join(
        f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>" for label, value in rows if value
    )
    return f'<dl class="dlg-facts">{items}</dl>' if items else ""


def _details_body(movie: dict, known_movie_ids, card_key: str | None) -> None:
    movie_id = movie.get("movie_id")
    title = normalize_title(movie.get("title"))
    details = load_details(movie)

    poster_col, info_col = st.columns([2, 3], gap="large")
    with poster_col:
        st.markdown(
            f'<img class="dlg-poster" src="{escape(poster_url(movie.get("image_url")), quote=True)}" '
            f'alt="Poster for {escape(title)}">',
            unsafe_allow_html=True,
        )

    with info_col:
        facts = [meta_line({"year": movie.get("year")})]
        if details and details["runtime"]:
            facts.append(f"{details['runtime']} min")
        st.markdown(
            f'<p class="dlg-meta">{escape("  |  ".join(f for f in facts if f))}</p>',
            unsafe_allow_html=True,
        )
        genre_chips = "".join(
            f'<span class="chip">{escape(g)}</span>' for g in movie_genres(movie.get("genres"))
        )
        if genre_chips:
            st.markdown(f'<div class="dlg-chips">{genre_chips}</div>', unsafe_allow_html=True)
        if details and details["tagline"]:
            st.markdown(f'<p class="dlg-tagline">{escape(details["tagline"])}</p>', unsafe_allow_html=True)
        st.markdown(
            f'<p class="dlg-rating">{escape(rating_summary(movie.get("mean_rating"), movie.get("n_ratings")))}</p>',
            unsafe_allow_html=True,
        )

        overview, source = load_synopsis(movie, details)
        if overview:
            st.markdown(f'<p class="dlg-overview">{escape(overview)}</p>', unsafe_allow_html=True)
            st.caption(f"Synopsis from {source}")
        else:
            st.caption("We could not find a synopsis for this movie.")
        facts_html = _facts_html(details)
        if facts_html:
            st.markdown(facts_html, unsafe_allow_html=True)

        if not is_missing(movie_id):
            st.markdown('<p class="dlg-label">Your rating</p>', unsafe_allow_html=True)
            st.feedback(
                "stars",
                key=f"{DIALOG_RATING_PREFIX}{int(movie_id)}",
                on_change=_sync_rating,
                args=(int(movie_id), known_movie_ids, card_key),
            )
            if st.session_state.get("_dialog_rating_error"):
                st.error(DIALOG_ERROR)

    year = None if is_missing(movie.get("year")) else int(movie["year"])
    imdb = imdb_link(movie.get("imdb_url"))
    st.markdown('<p class="dlg-label">Trailer and more</p>', unsafe_allow_html=True)
    link_col, imdb_col, _ = st.columns([2, 2, 3])
    link_col.link_button(
        "Watch on YouTube",
        youtube_search_url(title, year),
        type="primary",
        icon=":material/play_circle:",
    )
    if imdb:
        imdb_col.link_button("View on IMDb", imdb)


def open_movie_details(movie, known_movie_ids=None, card_key: str | None = None) -> None:
    """Open the details window for one movie (call it right after its button was clicked).

    `card_key` is the session key of that movie's stars on the page behind the window, so the
    card shows a rating given inside the window.
    """
    movie = dict(movie)
    movie_id = movie.get("movie_id")
    if not is_missing(movie_id):
        # the stars start from the viewer's saved rating; set before the window's widgets exist
        saved = st.session_state.get("movie_ratings", {}).get(int(movie_id))
        key = f"{DIALOG_RATING_PREFIX}{int(movie_id)}"
        if saved is not None:
            st.session_state[key] = saved - 1
        else:
            st.session_state.pop(key, None)
    st.session_state.pop("_dialog_rating_error", None)

    title = normalize_title(movie.get("title"), movie.get("year"))
    try:
        # closing the window re-runs the page, so a rating given inside it shows up behind it
        make_dialog = st.dialog(title, width="large", on_dismiss="rerun")
    except TypeError:  # an older Streamlit without on_dismiss
        make_dialog = st.dialog(title, width="large")
    make_dialog(_details_body)(movie, known_movie_ids, card_key)
