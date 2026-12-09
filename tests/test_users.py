"""Tests for account registration (Sprint 3 T2)."""
import pytest

from src.storage.database import connect, init_db
from src.storage.users import (
    RegistrationError,
    hash_password,
    register_user,
    validate_registration,
)


@pytest.fixture
def db(tmp_path):
    return init_db(tmp_path / "test.db")


def count_users(db):
    with connect(db) as conn:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]


def test_hash_is_salted_and_not_plaintext():
    first, second = hash_password("correct horse"), hash_password("correct horse")

    assert first.startswith("scrypt$")
    assert "correct horse" not in first
    assert first != second  # different salt every time


def test_register_stores_a_hash_not_the_password(db):
    user_id = register_user("anna", "s3cret-pass", db)

    with connect(db) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    assert row["username"] == "anna"
    assert row["password_hash"].startswith("scrypt$")
    assert "s3cret-pass" not in row["password_hash"]
    assert row["onboarding_completed"] == 0


def test_duplicate_username_is_rejected_case_insensitively(db):
    register_user("anna", "s3cret-pass", db)

    with pytest.raises(RegistrationError) as error:
        register_user("ANNA", "another-pass", db)

    assert "already taken" in error.value.messages[0]
    assert count_users(db) == 1


@pytest.mark.parametrize(
    "username, password",
    [
        ("", "s3cret-pass"),
        ("   ", "s3cret-pass"),
        ("ab", "s3cret-pass"),  # too short
        ("a" * 31, "s3cret-pass"),  # too long
        ("anna smith", "s3cret-pass"),  # space not allowed
        ("anna", ""),
        ("anna", "short"),
        ("anna", "x" * 129),
    ],
)
def test_invalid_input_is_rejected_and_nothing_is_stored(db, username, password):
    assert validate_registration(username, password)

    with pytest.raises(RegistrationError):
        register_user(username, password, db)

    assert count_users(db) == 0


def test_username_is_trimmed(db):
    user_id = register_user("  anna  ", "s3cret-pass", db)

    with connect(db) as conn:
        row = conn.execute("SELECT username FROM users WHERE id = ?", (user_id,)).fetchone()
    assert row["username"] == "anna"
