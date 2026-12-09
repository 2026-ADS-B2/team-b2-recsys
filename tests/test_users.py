"""Tests for registration and login (Sprint 3 T2 and T3)."""
import pytest

from src.storage.database import connect, init_db
from src.storage.users import (
    RegistrationError,
    authenticate,
    hash_password,
    register_user,
    validate_registration,
    verify_password,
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
    assert verify_password("correct horse", first)
    assert verify_password("correct horse", second)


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


def test_verify_rejects_wrong_password_and_garbage_hashes():
    stored = hash_password("correct horse")

    assert not verify_password("wrong horse", stored)
    assert not verify_password("correct horse", "not-a-hash")
    assert not verify_password("correct horse", "scrypt$x$y$z$!!$??")
    assert not verify_password("correct horse", "")


def test_valid_login_returns_the_user(db):
    user_id = register_user("anna", "s3cret-pass", db)

    user = authenticate("anna", "s3cret-pass", db)

    assert user.id == user_id
    assert user.username == "anna"
    assert user.onboarding_completed is False


def test_login_trims_username_and_ignores_case(db):
    register_user("Anna", "s3cret-pass", db)

    assert authenticate("  anna ", "s3cret-pass", db) is not None


@pytest.mark.parametrize(
    "username, password",
    [("anna", "wrong-pass"), ("nobody", "s3cret-pass"), ("", ""), ("anna", ""), ("anna", "x" * 500)],
)
def test_invalid_login_returns_none(db, username, password):
    register_user("anna", "s3cret-pass", db)

    assert authenticate(username, password, db) is None


def test_sql_injection_in_username_does_not_log_in(db):
    register_user("anna", "s3cret-pass", db)

    assert authenticate("anna' OR '1'='1", "anything", db) is None
