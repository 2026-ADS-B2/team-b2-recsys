"""Movie details and trailer from TMDB (Sprint 3 T17).

Only used when a viewer opens a movie (the details dialog), never while a page is drawn.
This module has no Streamlit code so it can be tested on its own; the app adds caching
(`app/movie_details.py`).

Everything here is best effort: with no token, no network or a movie without a trailer the
caller gets `None` / an empty field and shows what the catalog already has.
"""
import os
from urllib.parse import quote_plus, urlparse

import requests

TMDB_API_URL = "https://api.themoviedb.org/3"
TOKEN_NAME = "TMDB_READ_ACCESS_TOKEN"   # same name as in .streamlit/secrets.toml (poster script)
TIMEOUT_SECONDS = 6
MAX_CAST = 6


class TmdbError(Exception):
    """TMDB could not be reached or answered with something unusable."""


def tmdb_id_from_url(url) -> int | None:
    """'https://www.themoviedb.org/movie/603' -> 603 (None if there is no id)."""
    if not isinstance(url, str) or not url.strip():
        return None
    last = urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]
    return int(last) if last.isdigit() else None


def token_from_env(environ=None) -> str | None:
    """The TMDB read-access token from the environment, if set."""
    environ = os.environ if environ is None else environ
    return (environ.get(TOKEN_NAME) or "").strip() or None


def youtube_watch_url(key: str) -> str:
    return f"https://www.youtube.com/watch?v={key}"


def youtube_search_url(title: str, year=None) -> str:
    """A YouTube search for the trailer; always available, even without TMDB."""
    query = f"{title} {int(year)} official trailer" if year else f"{title} official trailer"
    return f"https://www.youtube.com/results?search_query={quote_plus(query)}"


def pick_trailer(videos: list[dict]) -> str | None:
    """The YouTube key of the best trailer: official Trailer > Trailer > Teaser."""
    candidates = [
        v for v in videos or []
        if v.get("site") == "YouTube" and v.get("key") and v.get("type") in ("Trailer", "Teaser")
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda v: (v["type"] != "Trailer", not v.get("official", False)))
    return candidates[0]["key"]


def _names(people, job_field: str, jobs: tuple[str, ...], limit: int = 2) -> list[str]:
    seen = []
    for person in people or []:
        name = person.get("name")
        if name and person.get(job_field) in jobs and name not in seen:
            seen.append(name)
    return seen[:limit]


def _money(value) -> str | None:
    """1_500_000 -> '$1.5M'; TMDB uses 0 for 'unknown', which gives None."""
    if not isinstance(value, (int, float)) or value <= 0:
        return None
    if value >= 1_000_000_000:
        return f"${value / 1_000_000_000:.1f}B"
    if value >= 1_000_000:
        return f"${value / 1_000_000:.0f}M" if value >= 10_000_000 else f"${value / 1_000_000:.1f}M"
    return f"${value:,.0f}"


def parse_details(payload: dict) -> dict:
    """Keep only what the dialog shows, from a /movie/{id}?append_to_response=credits answer."""
    credits = payload.get("credits") or {}
    cast = [person["name"] for person in credits.get("cast", []) if person.get("name")][:MAX_CAST]
    crew = credits.get("crew", [])
    runtime = payload.get("runtime")
    return {
        "overview": (payload.get("overview") or "").strip(),
        "tagline": (payload.get("tagline") or "").strip(),
        "runtime": int(runtime) if isinstance(runtime, (int, float)) and runtime > 0 else None,
        "cast": cast,
        "directors": _names(crew, "job", ("Director",)),
        "writers": _names(crew, "department", ("Writing",), limit=3),
        "composers": _names(crew, "job", ("Original Music Composer",), limit=1),
        "countries": [c["name"] for c in payload.get("production_countries") or [] if c.get("name")][:3],
        "language": next(
            (l["english_name"] for l in payload.get("spoken_languages") or [] if l.get("english_name")), None
        ),
        "budget": _money(payload.get("budget")),
        "revenue": _money(payload.get("revenue")),
    }


BACKDROP_BASE = "https://image.tmdb.org/t/p/w1280"


def fetch_backdrop_url(tmdb_id: int, token: str, session=None, timeout: float = TIMEOUT_SECONDS) -> str | None:
    """The wide backdrop picture of one movie (None when TMDB has none). Raises TmdbError on failure."""
    getter = session or requests
    try:
        response = getter.get(
            f"{TMDB_API_URL}/movie/{int(tmdb_id)}",
            params={"language": "en-US"},
            headers={"Authorization": f"Bearer {token}", "accept": "application/json"},
            timeout=timeout,
        )
        response.raise_for_status()
        path = response.json().get("backdrop_path")
    except (requests.RequestException, ValueError, TypeError, AttributeError) as exc:
        raise TmdbError(str(exc)) from exc
    return f"{BACKDROP_BASE}{path}" if path else None


def fetch_details(tmdb_id: int, token: str, session=None, timeout: float = TIMEOUT_SECONDS) -> dict:
    """Overview, runtime, cast and trailer key of one movie. Raises TmdbError on any failure."""
    getter = session or requests
    try:
        response = getter.get(
            f"{TMDB_API_URL}/movie/{int(tmdb_id)}",
            params={
                "language": "en-US",
                "append_to_response": "credits",
            },
            headers={"Authorization": f"Bearer {token}", "accept": "application/json"},
            timeout=timeout,
        )
        response.raise_for_status()
        return parse_details(response.json())
    except (requests.RequestException, ValueError, TypeError, AttributeError) as exc:
        raise TmdbError(str(exc)) from exc
