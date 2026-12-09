"""UI tests for the account creation form (Sprint 3 T2).

They run the real `app.auth` code in a tiny Streamlit script, so they do not
need the movie catalog or the API.
"""
import pytest
from streamlit.testing.v1 import AppTest

SCRIPT = """
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

from app.auth import render_register_form

render_register_form()
"""


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr("src.storage.database.DB_PATH", tmp_path / "ui.db")
    from src.storage.database import init_db

    init_db(tmp_path / "ui.db")
    return AppTest.from_string(SCRIPT, default_timeout=30).run()


def register(at, username, password, confirm=None):
    at.text_input(key="register_username").set_value(username)
    at.text_input(key="register_password").set_value(password)
    at.text_input(key="register_confirm").set_value(password if confirm is None else confirm)
    at.button[0].click()
    return at.run()


def test_register_shows_success_and_stores_a_hash(app, tmp_path):
    app = register(app, "anna", "s3cret-pass")

    assert any("Account created" in s.value for s in app.success)
    assert not app.error

    from src.storage.database import connect

    with connect(tmp_path / "ui.db") as conn:
        row = conn.execute("SELECT username, password_hash FROM users").fetchone()
    assert row["username"] == "anna"
    assert row["password_hash"].startswith("scrypt$")


def test_register_rejects_duplicates_and_mismatched_passwords(app):
    register(app, "anna", "s3cret-pass")

    app = register(app, "Anna", "other-pass1")
    assert any("already taken" in e.value for e in app.error)

    app = register(app, "bella", "s3cret-pass", confirm="different")
    assert any("do not match" in e.value for e in app.error)


def test_register_shows_validation_feedback(app):
    app = register(app, "ab", "short")

    messages = " ".join(e.value for e in app.error)
    assert "Username must be" in messages
    assert "Password must be" in messages
    assert not app.success
