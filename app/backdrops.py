"""Wide TMDB pictures for the banner of the Recommended page.

Only the few movies of the banner are asked for (in parallel, cached for a day). Anything that goes
wrong - no token, no network, no picture - leaves the movie as it is and the banner keeps using the poster.
"""
import time
from concurrent.futures import ThreadPoolExecutor

import streamlit as st

from app.card_html import is_missing
from app.movie_details import tmdb_token
from src.data.tmdb import TmdbError, fetch_backdrop_url, tmdb_id_from_url

FAILED_KEY = "_backdrop_failed_at"
RETRY_AFTER_SECONDS = 300


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def _cached_backdrop(tmdb_id: int, token: str) -> str | None:
    return fetch_backdrop_url(tmdb_id, token)       # an exception is never cached


def _safe_backdrop(tmdb_id: int, token: str):
    try:
        return tmdb_id, _cached_backdrop(tmdb_id, token), False
    except TmdbError:
        return tmdb_id, None, True


def with_backdrops(slides: list[tuple[dict, str | None]]) -> list[tuple[dict, str | None]]:
    """Add `backdrop_url` to the movies of the banner slides where TMDB has a picture."""
    token = tmdb_token()
    if not token or not slides:
        return slides
    failed_at = st.session_state.setdefault(FAILED_KEY, {})
    ids = {}
    for movie, _ in slides:
        tmdb_id = None if is_missing(movie.get("tmdb_url")) else tmdb_id_from_url(movie.get("tmdb_url"))
        if tmdb_id is not None and time.time() - failed_at.get(tmdb_id, 0) >= RETRY_AFTER_SECONDS:
            ids[tmdb_id] = None
    if not ids:
        return slides
    with ThreadPoolExecutor(max_workers=5) as pool:
        for tmdb_id, url, failed in pool.map(lambda i: _safe_backdrop(i, token), list(ids)):
            ids[tmdb_id] = url
            if failed:
                failed_at[tmdb_id] = time.time()
    result = []
    for movie, note in slides:
        tmdb_id = None if is_missing(movie.get("tmdb_url")) else tmdb_id_from_url(movie.get("tmdb_url"))
        url = ids.get(tmdb_id)
        result.append(({**movie, "backdrop_url": url} if url else movie, note))
    return result
