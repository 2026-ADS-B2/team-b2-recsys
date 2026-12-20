"""Tests for the local user and rating database (Sprint 3 T1)."""
import sqlite3

import pytest

from src.storage.database import connect, init_db


def add_user(conn, username="anna"):
    cur = conn.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, "hash")
    )
    return cur.lastrowid


def test_init_creates_users_and_ratings_tables(tmp_path):
    db = init_db(tmp_path / "test.db")

    with connect(db) as conn:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        tables = {row["name"] for row in rows}

    assert {"users", "ratings"} <= tables


def test_init_can_run_twice_and_keeps_data(tmp_path):
    db = init_db(tmp_path / "test.db")
    with connect(db) as conn:
        user_id = add_user(conn)
        conn.execute("INSERT INTO ratings (user_id, movie_id, rating) VALUES (?, 1, 5)", (user_id,))

    init_db(db)  # like restarting the app

    with connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
        assert conn.execute("SELECT rating FROM ratings").fetchone()["rating"] == 5


def test_username_must_be_unique(tmp_path):
    db = init_db(tmp_path / "test.db")
    with connect(db) as conn:
        add_user(conn, "anna")
        with pytest.raises(sqlite3.IntegrityError):
            add_user(conn, "Anna")  # case-insensitive


def test_one_rating_per_user_and_movie(tmp_path):
    db = init_db(tmp_path / "test.db")
    with connect(db) as conn:
        user_id = add_user(conn)
        conn.execute("INSERT INTO ratings (user_id, movie_id, rating) VALUES (?, 1, 4)", (user_id,))
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO ratings (user_id, movie_id, rating) VALUES (?, 1, 2)", (user_id,)
            )


def test_rating_must_be_between_1_and_5(tmp_path):
    db = init_db(tmp_path / "test.db")
    with connect(db) as conn:
        user_id = add_user(conn)
        for bad in (0, 6):
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO ratings (user_id, movie_id, rating) VALUES (?, 1, ?)", (user_id, bad)
                )


def test_rating_needs_an_existing_user(tmp_path):
    db = init_db(tmp_path / "test.db")
    conn = connect(db)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO ratings (user_id, movie_id, rating) VALUES (999, 1, 3)")