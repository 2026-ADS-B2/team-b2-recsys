"""UI tests for the entry screen, login, logout and guest mode (Sprint 3 T2-T4).

They run the real `app.auth` code in a tiny Streamlit script, so they do not
need the movie catalog or the API.
"""
import pytest
from streamlit.testing.v1 import AppTest

SCRIPT = """
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

import streamlit as st
from app.auth import is_guest, require_viewer
from app.topbar import render_topbar

viewer = require_viewer()
render_topbar(viewer, show_update=False)   # the log-out button lives in the top bar (S3 T17)
st.write("INSIDE APP")
st.write("guest" if is_guest(viewer) else f"account:{viewer['user_id']}")
"""


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr("src.storage.database.DB_PATH", tmp_path / "ui.db")
    from src.storage.database import init_db

    init_db(tmp_path / "ui.db")
    return AppTest.from_string(SCRIPT, default_timeout=30).run()


def texts(at):
    return [m.value for m in at.markdown]


def register(at, username, password, confirm=None):
    at.text_input(key="register_username").set_value(username)
    at.text_input(key="register_password").set_value(password)
    at.text_input(key="register_confirm").set_value(password if confirm is None else confirm)
    at.button[1].click()  # "Create account" (button 0 is "Log in")
    return at.run()


def login(at, username, password):
    at.text_input(key="login_username").set_value(username)
    at.text_input(key="login_password").set_value(password)
    at.button[0].click()
    return at.run()


def test_entry_screen_blocks_the_app_until_login(app):
    assert "INSIDE APP" not in texts(app)
    assert [t.label for t in app.tabs] == ["Log in", "Create account"]
    assert any(b.label == "Continue as guest" for b in app.button)


def test_register_then_login_then_logout(app):
    app = register(app, "anna", "s3cret-pass")
    assert any("Account created" in s.value for s in app.success)

    app = login(app, "anna", "s3cret-pass")
    assert "INSIDE APP" in texts(app)
    assert any(t.startswith("account:") for t in texts(app))
    assert app.session_state.viewer["username"] == "anna"

    next(b for b in app.button if b.label == "Log out").click()
    app = app.run()
    assert "INSIDE APP" not in texts(app)
    assert "viewer" not in app.session_state


def test_failed_login_gives_one_generic_message(app):
    register(app, "anna", "s3cret-pass")

    wrong_password = login(app, "anna", "nope-nope-1")
    first = [e.value for e in wrong_password.error]
    unknown_user = login(wrong_password, "ghost", "nope-nope-1")
    second = [e.value for e in unknown_user.error]

    assert first == second == ["Invalid username or password."]
    assert "INSIDE APP" not in texts(unknown_user)


def test_logout_clears_the_previous_viewers_state(app):
    register(app, "anna", "s3cret-pass")
    app = login(app, "anna", "s3cret-pass")
    app.session_state.movie_ratings = {1: 5, 2: 3}
    app.session_state["rating_1"] = 4
    app.session_state.recommendations = {"items": [], "fallback": False}

    next(b for b in app.button if b.label == "Log out").click()
    app = app.run()

    for key in ("movie_ratings", "rating_1", "recommendations", "viewer"):
        assert key not in app.session_state


def test_guest_enters_without_an_account_and_without_database_rows(app, tmp_path):
    next(b for b in app.button if b.label == "Continue as guest").click()
    app = app.run()

    assert "INSIDE APP" in texts(app)
    assert "guest" in texts(app)
    assert app.session_state.viewer == {"type": "guest"}
    assert app.session_state.movie_ratings == {}

    from src.storage.database import connect

    with connect(tmp_path / "ui.db") as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM ratings").fetchone()[0] == 0


def test_leaving_guest_mode_clears_the_guest_ratings(app):
    next(b for b in app.button if b.label == "Continue as guest").click()
    app = app.run()
    app.session_state.movie_ratings = {1: 5, 2: 3}
    app.session_state["rating_1"] = 4

    next(b for b in app.button if b.label == "Leave guest mode").click()
    app = app.run()

    for key in ("movie_ratings", "rating_1", "viewer"):
        assert key not in app.session_state
    assert "INSIDE APP" not in texts(app)
