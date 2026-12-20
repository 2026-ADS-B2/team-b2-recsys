"""The movie details window (Sprint 3 T17).

Clicking a poster (or a banner button) opens an `st.dialog` on the same page: big poster, title, year,
runtime, genre chips, synopsis, director, cast and a few more facts, ratings and the viewer's own stars,
so a movie can be rated right there. Streamlit closes it with Esc and keeps the keyboard focus inside.

Synopsis and facts come from TMDB (requested only when a movie is opened, cached); when TMDB is not
available the synopsis comes from Wikipedia. Without any of them the window shows what the catalog has.
The trailer is a "Watch on YouTube" link (a search for the trailer), never an embedded player.

Previous / Next buttons at the top move to the neighbouring movie of the list the window was opened from
(`app/details_nav.py`): a short list (a carousel row, the banner) goes round, a long one (Popular,
All recommendations, ...) stops at its last movie and carries on into the next page. The movie shown is
kept in st.session_state[NAV_KEY]; the window is a fragment, so the buttons only redraw the window.
The stars of the window and of the cards are always drawn from the saved ratings (`show_saved_stars`).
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
from app.details_nav import can_step, page_for_index, position_text, step_index
from app.prefetch import cached_call, warm
from app.ratings_state import apply_star_change, show_saved_stars
from src.data.catalog import load_catalog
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
DIALOG_TITLE = "Movie details"
NAV_KEY = "_details_nav"


def tmdb_token() -> str | None:
    """The token from `.streamlit/secrets.toml` or the environment; None when there is none."""
    try:
        token = st.secrets.get(TOKEN_NAME)
    except Exception:  # no secrets file at all  # noqa: BLE001
        token = None
    return (str(token).strip() if token else "") or token_from_env(os.environ)


def _cached_details(tmdb_id: int, token: str) -> dict:
    """Successful answers are kept for a day, shared by all sessions; an exception is never kept.
    Neighbouring movies are requested in advance (`_prefetch_neighbors`), so this is often instant."""
    return cached_call(fetch_details, tmdb_id, token, ttl=24 * 3600).result()


def _cached_wikipedia_synopsis(title: str, year) -> str | None:
    return cached_call(fetch_synopsis, title, year, ttl=7 * 24 * 3600).result()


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


def _sync_rating(movie_id: int, known_movie_ids, widget_key: str) -> None:
    """Stars changed inside the window: save (or, if the selected star was clicked again, remove) the rating.

    Only the saved ratings are changed. The cards behind the window draw their stars from those
    ratings the next time the page runs (when the window is closed), so nothing here touches them."""
    stars = st.session_state.get(widget_key)
    if apply_star_change(movie_id, stars, known_movie_ids):
        st.session_state.pop("_dialog_rating_error", None)
    else:
        st.session_state["_dialog_rating_error"] = True


@st.cache_resource(show_spinner=False)
def _catalog_by_id():
    return load_catalog().set_index("movie_id", drop=False)


def _movie_for(movie_id, opened: dict) -> dict:
    """The catalog row of a movie of the list (the movie the window was opened with is used as it is)."""
    if not is_missing(opened.get("movie_id")) and int(opened["movie_id"]) == int(movie_id):
        return opened
    try:
        row = _catalog_by_id().loc[movie_id]
    except KeyError:
        return {"movie_id": movie_id}
    return {**row.to_dict(), "movie_id": movie_id}


def _step(delta: int) -> None:
    """Previous / Next button: show the neighbouring movie (and move the page behind the window along)."""
    nav = st.session_state.get(NAV_KEY)
    if not nav:
        return
    nav["index"] = step_index(nav["index"], delta, len(nav["ids"]), nav["wrap"])
    page = page_for_index(nav["index"], nav.get("page_size"))
    if nav.get("page_key") and page:
        st.session_state[nav["page_key"]] = page      # the page shown after the window is closed


def _warm_movie(movie: dict, token: str | None) -> None:
    """Load what the window will need for this movie (runs in a background thread: no st.* in here)."""
    tmdb_id = tmdb_id_from_url(movie.get("tmdb_url"))
    details = _cached_details(tmdb_id, token) if tmdb_id is not None and token else None
    if not (details and details["overview"]):
        year = None if is_missing(movie.get("year")) else int(movie["year"])
        _cached_wikipedia_synopsis(normalize_title(movie.get("title")), year)


def _neighbours(nav: dict) -> list[dict]:
    """The movies one and two steps away in both directions (those the viewer is most likely to open next)."""
    ids, index, seen, movies = nav["ids"], nav["index"], {nav["index"]}, []
    for delta in (1, -1, 2, -2):
        other = step_index(index, delta, len(ids), nav["wrap"])
        if other not in seen:
            seen.add(other)
            movies.append(_movie_for(ids[other], {}))
    return movies


def _arrows(nav: dict | None) -> None:
    """The round Previous / Next arrows (only if the window has a list). The CSS places them in the top right
    corner of the window, next to the close button, so they take no room of their own.
    The position ("6 of 10") is only in the arrows' tooltips."""
    if not nav or len(nav["ids"]) < 2:
        return
    total, index, wrap = len(nav["ids"]), nav["index"], nav["wrap"]
    where = position_text(index, total)
    with st.container(horizontal=True, gap="small", key="dlgnav"):
        st.button(
            "\u2039", key="dlg_prev", on_click=_step, args=(-1,), width="content",
            disabled=not can_step(index, -1, total, wrap), help=f"Previous movie ({where})",
        )
        st.button(
            "\u203a", key="dlg_next", on_click=_step, args=(1,), width="content",
            disabled=not can_step(index, 1, total, wrap), help=f"Next movie ({where})",
        )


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


def _details_body(movie: dict, known_movie_ids) -> None:
    nav = st.session_state.get(NAV_KEY)
    neighbours = []
    if nav and nav["ids"]:
        movie = _movie_for(nav["ids"][nav["index"]], movie)
        if len(nav["ids"]) > 1:
            neighbours = _neighbours(nav)

    movie_id = movie.get("movie_id")
    title = normalize_title(movie.get("title"))
    # the posters of the neighbouring movies are loaded in advance by the browser (invisible images)
    preload = "".join(
        f'<img src="{escape(poster_url(m.get("image_url")), quote=True)}" alt="" loading="eager">' for m in neighbours
    )
    _arrows(nav if neighbours else None)
    details = load_details(movie)

    poster_col, info_col = st.columns([2, 3], gap="large")
    with poster_col:
        st.markdown(
            f'<img class="dlg-poster" src="{escape(poster_url(movie.get("image_url")), quote=True)}" '
            f'alt="Poster for {escape(title)}">',
            unsafe_allow_html=True,
        )
        # right under the poster (not at the bottom of the window), so the links stay next to it
        year = None if is_missing(movie.get("year")) else int(movie["year"])
        imdb = imdb_link(movie.get("imdb_url"))
        st.markdown('<p class="dlg-label dlg-label-trailer">Trailer and more</p>', unsafe_allow_html=True)
        link_col, imdb_col = st.columns([1.3, 1], gap="small")
        link_col.link_button(
            "Watch on YouTube",
            youtube_search_url(title, year),
            type="primary",
            icon=":material/play_circle:",
            width="stretch",
        )
        if imdb:
            imdb_col.link_button("View on IMDb", imdb, width="stretch")

    with info_col:
        st.markdown(
            f'<h2 class="dlg-title">{escape(normalize_title(movie.get("title"), movie.get("year")))}</h2>'
            f'<div class="dlg-preload" aria-hidden="true">{preload}</div>',
            unsafe_allow_html=True,
        )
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
            star_key = f"{DIALOG_RATING_PREFIX}{int(movie_id)}"
            show_saved_stars(star_key, int(movie_id))      # fixed key per movie, value forced from the saved rating
            st.feedback(
                "stars",
                key=star_key,
                on_change=_sync_rating,
                args=(int(movie_id), known_movie_ids, star_key),
            )
            if st.session_state.get("_dialog_rating_error"):
                st.error(DIALOG_ERROR)

    # the window is drawn: now get the neighbours' texts ready in the background
    token = tmdb_token()
    for other in neighbours:
        warm(_warm_movie, other, token)


def open_movie_details(movie, known_movie_ids=None, nav: dict | None = None) -> None:
    """Open the details window for one movie (call it right after its button was clicked).

    `nav` is `DetailsNav(...).at(position)`: the list the movie belongs to and its place in it, which
    the Previous / Next buttons use. Without it the window shows just this movie.
    """
    movie = dict(movie)
    st.session_state.pop("_dialog_rating_error", None)
    st.session_state[NAV_KEY] = dict(nav) if nav and nav.get("ids") else None

    try:
        # closing the window re-runs the page, so a rating given inside it shows up behind it
        make_dialog = st.dialog(DIALOG_TITLE, width="large", on_dismiss="rerun")
    except TypeError:  # an older Streamlit without on_dismiss
        make_dialog = st.dialog(DIALOG_TITLE, width="large")
    make_dialog(_details_body)(movie, known_movie_ids)
