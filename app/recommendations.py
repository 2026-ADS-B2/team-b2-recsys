"""Recommendation requests for the movie app (Sprint 2 T11).

Kept out of movie_app.py so it can be tested without running Streamlit.
"""
import os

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