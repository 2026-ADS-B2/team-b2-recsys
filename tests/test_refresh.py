"""Tests for refreshing recommendations from the current ratings (Sprint 3 T16)."""
import re
from datetime import UTC, date, datetime, timedelta

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from app.ratings_state import latest_viewer_ratings
from app.recommendations import (
    RecommendationError,
    build_recommendations,
    format_refresh_time,
)
from tests.helpers import movie_card_text

NOW = datetime(2026, 12, 12, 14, 5, 9, tzinfo=UTC)


def make_catalog(n=8):
    ids = list(range(1, n + 1))
    return pd.DataFrame({
        "movie_id": ids,
        "title": [f"Movie {i}" for i in ids],
        "year": [2000 + i for i in ids],
        "genres": [["Drama"] if i % 2 else ["Comedy"] for i in ids],
        "n_ratings": [100 - i for i in ids],
        "mean_rating": [4.0] * n,
        "popularity_rank": ids,
        "imdb_id": [None] * n,
        "imdb_url": [None] * n,
        "tmdb_url": [None] * n,
        "image_url": ["https://placehold.co/300x450"] * n,
    })


class FakeApi:
    """Stands in for fetch_recommendations: records requests, answers with unrated catalog movies."""

    def __init__(self, fail=False):
        self.fail = fail
        self.requests = []

    def __call__(self, ratings, n=100, api_url=None):
        self.requests.append(ratings)
        if self.fail:
            raise RecommendationError("service down")
        rated = {r["movie_id"] for r in ratings}
        # deliberately also return a rated movie: it must still not be shown
        return [{"movie_id": m, "title": f"Movie {m}", "score": 1.0 / m, "source": "knn"}
                for m in range(1, 9) if m not in rated or m == min(rated)]


# --- build_recommendations / format_refresh_time -------------------------------------------

def test_refresh_sends_current_ratings_and_replaces_the_list():
    api = FakeApi()

    result = build_recommendations({3: 5, 1: 2}, make_catalog(), fetch=api, now=NOW)

    assert api.requests == [[{"movie_id": 1, "rating": 2}, {"movie_id": 3, "rating": 5}]]
    assert result["fallback"] is False
    assert [item["movie_id"] for item in result["items"]] == [2, 4, 5, 6, 7, 8]
    assert result["refreshed_at"] == "2026-12-12T14:05:09+00:00"
    assert result["ratings"] == {1: 2, 3: 5}


def test_changed_ratings_are_used_on_the_next_refresh():
    api = FakeApi()
    first = build_recommendations({1: 5}, make_catalog(), fetch=api, now=NOW)
    second = build_recommendations({1: 2, 4: 5}, make_catalog(), fetch=api,
                                   now=NOW + timedelta(minutes=1))

    assert api.requests[1] == [{"movie_id": 1, "rating": 2}, {"movie_id": 4, "rating": 5}]
    assert 4 in {item["movie_id"] for item in first["items"]}
    assert not {1, 4} & {item["movie_id"] for item in second["items"]}
    assert second["refreshed_at"] > first["refreshed_at"]


def test_api_failure_uses_the_popular_fallback_without_rated_movies():
    result = build_recommendations({1: 5, 2: 4}, make_catalog(), fetch=FakeApi(fail=True), now=NOW)

    assert result["fallback"] is True
    assert [item["movie_id"] for item in result["items"]] == [3, 4, 5, 6, 7, 8]
    assert {item["source"] for item in result["items"]} == {"popular"}
    assert result["refreshed_at"] == "2026-12-12T14:05:09+00:00"


def test_refresh_time_shows_the_date_only_when_it_is_not_today():
    assert format_refresh_time("2026-12-12T14:05:09+00:00", today=date(2026, 12, 12)) == "14:05:09"
    assert format_refresh_time("2026-12-11T09:00:00+00:00", today=date(2026, 12, 12)) == "11 Dec 2026, 09:00:00"


# --- latest_viewer_ratings ------------------------------------------------------------------

def test_account_ratings_are_reread_from_the_database(tmp_path):
    from src.storage.database import init_db
    from src.storage.ratings import save_rating
    from src.storage.users import register_user

    db = tmp_path / "t.db"
    init_db(db)
    user_id = register_user("anna", "s3cret-pass", db_path=db)
    session = {"movie_ratings": {1: 3}, "ratings_loaded_for": user_id}   # stale session copy
    save_rating(user_id, 1, 5, db_path=db)                                # changed elsewhere
    save_rating(user_id, 2, 4, db_path=db)

    from src.storage import database
    old_path, database.DB_PATH = database.DB_PATH, db
    try:
        ratings = latest_viewer_ratings({"type": "account", "user_id": user_id}, session)
    finally:
        database.DB_PATH = old_path

    assert ratings == {1: 5, 2: 4}
    assert session["movie_ratings"] == {1: 5, 2: 4}


def test_guest_ratings_come_from_the_session_only():
    session = {"movie_ratings": {7: 4}}

    assert latest_viewer_ratings({"type": "guest"}, session) == {7: 4}


# --- the real app, with a fake catalog and API ----------------------------------------------

@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr("src.storage.database.DB_PATH", tmp_path / "ui.db")
    monkeypatch.setattr("src.data.catalog.load_catalog", lambda *a, **k: make_catalog())
    api = FakeApi()
    monkeypatch.setattr("app.recommendations.fetch_recommendations", api)

    at = AppTest.from_file("../app/movie_app.py", default_timeout=30)
    at.session_state.viewer = {"type": "guest"}
    at.session_state.onboarding_complete = True   # S3 T14: skip the first-use screen
    at.session_state.movie_ratings = {1: 5, 2: 4}
    at.api = api
    return at.run()


def shown_titles(at):
    return [
        re.sub(r" \(\d{4}\)$", "", title)
        for title in movie_card_text(at, "movie-card-title")
    ]

def status_text(at):
    return movie_card_text(at, "status-line")


def notices(at):
    return movie_card_text(at, "notice")




def click(at, key):
    at.button(key=key).click()
    return at.run()


def test_refresh_button_shows_new_list_and_refresh_time(app):
    app = click(app, "refresh_recommendations")

    assert app.api.requests[-1] == [
        {"movie_id": 1, "rating": 5},
        {"movie_id": 2, "rating": 4},
    ]
    assert shown_titles(app) == [f"Movie {i}" for i in range(3, 9)]
    assert any("based on the 2 movies you rated" in c for c in status_text(app))

def test_new_rating_is_hidden_at_once_and_used_after_refresh(app):
    app = click(app, "refresh_recommendations")
    assert "Movie 3" in shown_titles(app)

    app.session_state.movie_ratings = {1: 5, 2: 4, 3: 1}
    app = app.run()

    assert "Movie 3" not in shown_titles(app)
    assert any("You rated new movies since this list was made." in n for n in notices(app))

    app = click(app, "refresh_recommendations")

    assert app.api.requests[-1][-1] == {"movie_id": 3, "rating": 1}
    assert not notices(app)
    assert any("based on the 3 movies you rated" in c for c in status_text(app))


def test_refresh_is_disabled_without_ratings(app):
    app.session_state.movie_ratings = {}
    app = app.run()

    assert app.button(key="refresh_recommendations").disabled
