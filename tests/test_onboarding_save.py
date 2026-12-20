"""Tests for saving onboarding and entering the app (Sprint 3 T15)."""
import sqlite3

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src.storage.database import init_db
from src.storage.onboarding import (
    OnboardingError,
    complete_onboarding,
    onboarding_completed,
)
from src.storage.ratings import RatingError, get_ratings, save_rating
from src.storage.users import authenticate, register_user
from tests.test_onboarding_screen import make_catalog

FIVE = {1: 5, 2: 4, 3: 4, 4: 2, 5: 3}


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "recsys.db"
    init_db(path)
    return path


# --- storage ------------------------------------------------------------------------------------

def test_complete_onboarding_saves_missing_ratings_then_marks_the_account(db):
    user_id = register_user("anna", "s3cret-pass", db_path=db)
    save_rating(user_id, 1, 5, db_path=db)                 # one star click was already saved

    saved = complete_onboarding(user_id, FIVE, db_path=db)

    assert saved == get_ratings(user_id, db_path=db)
    assert dict(sorted(saved.items())) == FIVE
    assert onboarding_completed(user_id, db_path=db)
    assert authenticate("anna", "s3cret-pass", db_path=db).onboarding_completed


def test_fewer_than_five_saved_ratings_do_not_complete_onboarding(db):
    user_id = register_user("anna", "s3cret-pass", db_path=db)

    with pytest.raises(OnboardingError, match="4 of 5"):
        complete_onboarding(user_id, {1: 5, 2: 4, 3: 4, 4: 2}, db_path=db)

    assert not onboarding_completed(user_id, db_path=db)


def test_a_failed_save_does_not_complete_onboarding(db):
    user_id = register_user("anna", "s3cret-pass", db_path=db)

    with pytest.raises(RatingError):
        complete_onboarding(user_id, {**FIVE, 999: 4}, known_movie_ids=set(FIVE), db_path=db)

    assert not onboarding_completed(user_id, db_path=db)


def test_onboarding_is_marked_only_for_that_account(db):
    anna = register_user("anna", "s3cret-pass", db_path=db)
    ben = register_user("ben", "s3cret-pass", db_path=db)

    complete_onboarding(anna, FIVE, db_path=db)

    assert onboarding_completed(anna, db_path=db)
    assert not onboarding_completed(ben, db_path=db)
    assert get_ratings(ben, db_path=db) == {}


# --- the real app -------------------------------------------------------------------------------

class FakeApi:
    """Stands in for fetch_recommendations; remembers which ratings it was sent."""

    def __init__(self):
        self.requests = []

    def __call__(self, ratings, n=100, **kwargs):
        self.requests.append({r["movie_id"]: r["rating"] for r in ratings})
        rated = {r["movie_id"] for r in ratings}
        return [{"movie_id": m, "title": f"Movie {m}", "score": 1 - m / 100, "source": "knn"}
                for m in range(1, 41) if m not in rated][:20]


@pytest.fixture
def env(tmp_path, monkeypatch):
    db = tmp_path / "ui.db"
    monkeypatch.setattr("src.storage.database.DB_PATH", db)
    monkeypatch.setattr("src.data.catalog.load_catalog", lambda *a, **k: make_catalog())
    api = FakeApi()
    monkeypatch.setattr("app.recommendations.fetch_recommendations", api)
    st.cache_data.clear()
    init_db(db)
    yield db, api
    st.cache_data.clear()


def start(viewer, ratings=None):
    at = AppTest.from_file("../app/movie_app.py", default_timeout=30)
    at.session_state.viewer = viewer
    if ratings is not None:
        at.session_state.movie_ratings = dict(ratings)
    return at.run()


def press_continue(at):
    at.button(key="onboarding_continue").click()
    return at.run()


def titles(at):
    return [t.value for t in at.title]


def recommended_ids(at):
    return [item["movie_id"] for item in at.session_state.recommendations["items"]]


def test_account_continue_saves_ratings_and_opens_first_recommendations(env):
    db, api = env
    user_id = register_user("anna", "s3cret-pass", db_path=db)
    for movie_id, rating in list(FIVE.items())[:3]:          # two star saves "failed"
        save_rating(user_id, movie_id, rating, db_path=db)
    viewer = {"type": "account", "user_id": user_id, "username": "anna"}

    at = start(viewer)                                         # loads the 3 saved ratings
    at.session_state.movie_ratings = dict(FIVE)
    at = press_continue(at.run())

    assert dict(sorted(get_ratings(user_id, db_path=db).items())) == FIVE
    assert onboarding_completed(user_id, db_path=db)
    assert api.requests == [FIVE]                              # built from the onboarding ratings
    assert not set(recommended_ids(at)) & set(FIVE)           # rated movies are excluded
    assert "Recommended" in titles(at)
    assert not at.exception


def test_account_stays_on_welcome_screen_if_saving_fails(env, monkeypatch):
    db, api = env
    user_id = register_user("anna", "s3cret-pass", db_path=db)

    def broken(*args, **kwargs):
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr("app.onboarding_screen.complete_onboarding", broken)

    at = start({"type": "account", "user_id": user_id, "username": "anna"})
    at.session_state.movie_ratings = dict(FIVE)
    at = press_continue(at.run())

    assert "What do you like to watch?" in titles(at)
    assert any("could not be saved" in e.value for e in at.error)
    assert "onboarding_complete" not in at.session_state or not at.session_state["onboarding_complete"]
    assert not onboarding_completed(user_id, db_path=db)
    assert api.requests == []


def test_returning_account_skips_onboarding_after_login(env):
    db, _ = env
    user_id = register_user("anna", "s3cret-pass", db_path=db)
    complete_onboarding(user_id, FIVE, db_path=db)

    at = AppTest.from_file("../app/movie_app.py", default_timeout=30).run()
    at.text_input(key="login_username").set_value("anna")
    at.text_input(key="login_password").set_value("s3cret-pass")
    next(b for b in at.button if b.label == "Log in").click()
    at = at.run()

    assert at.session_state.onboarding_complete is True
    assert "What do you like to watch?" not in titles(at)
    assert "Recommended" in titles(at)


def test_new_account_sees_onboarding_after_login(env):
    db, _ = env
    register_user("ben", "s3cret-pass", db_path=db)

    at = AppTest.from_file("../app/movie_app.py", default_timeout=30).run()
    at.text_input(key="login_username").set_value("ben")
    at.text_input(key="login_password").set_value("s3cret-pass")
    next(b for b in at.button if b.label == "Log in").click()
    at = at.run()

    assert "What do you like to watch?" in titles(at)


def test_guest_continue_keeps_ratings_in_session_only(env):
    db, api = env

    at = press_continue(start({"type": "guest"}, FIVE))

    assert api.requests == [FIVE]
    assert not set(recommended_ids(at)) & set(FIVE)
    assert "Recommended" in titles(at)
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM ratings").fetchone()[0] == 0
