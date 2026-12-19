"""Recommendation requests for the movie app (Sprint 2 T11, refresh in Sprint 3 T16).

Kept out of movie_app.py so it can be tested without running Streamlit.
"""
import os
from datetime import datetime

import pandas as pd
import requests

API_URL = os.environ.get("RECSYS_API_URL", "http://localhost:8000")
TIMEOUT_SECONDS = 5
N_RECOMMENDATIONS = 100


class RecommendationError(Exception):
    """The recommendation service did not return usable recommendations."""


def paginate_recommendations(
    items: list[dict], page: int, page_size: int = 15
) -> tuple[list[dict], int, int]:
    """Return one page of items, the clamped page number, and total page count."""
    if page_size < 1:
        raise ValueError("page_size must be positive")

    total_pages = max(1, (len(items) + page_size - 1) // page_size)
    page = min(max(page, 1), total_pages)
    page_start = (page - 1) * page_size
    return items[page_start : page_start + page_size], page, total_pages


def fetch_recommendations(
    ratings: list[dict], n: int = N_RECOMMENDATIONS, api_url: str = API_URL
) -> list[dict]:
    """POST the session ratings ([{"movie_id": 1, "rating": 4}, ...]) to the API.

    Returns the API items: movie_id, title, score and, for the kNN model, source.
    Raises RecommendationError if the service is unreachable, answers with an error
    or returns something unexpected.
    """
    try:
        response = requests.post(
            f"{api_url.rstrip('/')}/recommend",
            json={"ratings": ratings, "n": n},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        items = response.json()["items"]
        if not items or not all({"movie_id", "title", "score"} <= set(item) for item in items):
            raise ValueError("empty or malformed recommendation list")
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        raise RecommendationError(str(exc)) from exc
    return items


def popular_fallback(catalog: pd.DataFrame, rated_ids, n: int = N_RECOMMENDATIONS) -> list[dict]:
    """Most popular movies the viewer has not rated. The catalog is already in popularity order."""
    unrated = catalog[~catalog["movie_id"].isin(set(rated_ids))].head(n)
    return [
        {"movie_id": int(row.movie_id), "title": row.title, "source": "popular"}
        for row in unrated.itertuples()
    ]


def build_recommendations(ratings: dict, catalog: pd.DataFrame, fetch=None, now=None) -> dict:
    """Turn the viewer's current ratings ({movie_id: stars}) into a fresh recommendation result.

    Asks the API for ratings-based recommendations; if the request fails, uses the existing
    popular-movies fallback. Rated movies are never in the result. The returned dict replaces
    the old st.session_state.recommendations:
        items:        recommended movies, best first
        fallback:     True if the API failed and items are popular movies
        refreshed_at: when this result was made (ISO 8601, local time)
        ratings:      the ratings it was made from, to tell if they changed since
    """
    fetch = fetch or fetch_recommendations
    payload = [{"movie_id": int(m), "rating": int(r)} for m, r in sorted(ratings.items())]
    try:
        items, fallback = fetch(payload, n=N_RECOMMENDATIONS), False
    except RecommendationError:
        items, fallback = popular_fallback(catalog, ratings.keys(), n=N_RECOMMENDATIONS), True

    rated = set(ratings)
    return {
        "items": [item for item in items if item["movie_id"] not in rated],
        "fallback": fallback,
        "refreshed_at": (now or datetime.now().astimezone()).isoformat(timespec="seconds"),
        "ratings": {int(m): int(r) for m, r in ratings.items()},
    }


def format_refresh_ago(refreshed_at: str, now=None) -> str:
    """'just now', '5 minutes ago', '2 hours ago' or '3 days ago' (no exact clock time)."""
    moment = datetime.fromisoformat(refreshed_at)
    now = now or datetime.now(moment.tzinfo)
    seconds = max(0, int((now - moment).total_seconds()))
    if seconds < 60:
        return "just now"
    for size, unit in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds >= size:
            n = seconds // size
            return f"{n} {unit}{'' if n == 1 else 's'} ago"
    return "just now"


def format_refresh_time(refreshed_at: str, today=None) -> str:
    """'14:05:09' for a refresh made today, '12 Dec 2026, 14:05:09' otherwise."""
    moment = datetime.fromisoformat(refreshed_at)
    today = today or datetime.now(moment.tzinfo).date()
    if moment.date() == today:
        return f"{moment:%H:%M:%S}"
    return f"{moment:%d %b %Y, %H:%M:%S}"
