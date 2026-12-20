"""Local SQLite storage for registered users and their movie ratings (Sprint 3 T1).

The database is a single local file (default: db/recsys.db, override with RECSYS_DB_PATH).
It is created on app startup and is not tracked by Git or DVC.
Guest ratings are never stored here: they live only in the Streamlit session.
"""
import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.environ.get("RECSYS_DB_PATH", "db/recsys.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    username             TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash        TEXT    NOT NULL,
    onboarding_completed INTEGER NOT NULL DEFAULT 0,
    created_at           TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS ratings (
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    movie_id   INTEGER NOT NULL,
    rating     INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    updated_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, movie_id)
);
"""


def connect(db_path=None) -> sqlite3.Connection:
    """Open a connection; rows can be read like dicts (row["username"])."""
    path = Path(db_path) if db_path else DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=None) -> Path:
    """Create the tables if they do not exist yet. Safe to call on every start."""
    path = Path(db_path) if db_path else DB_PATH
    with connect(path) as conn:
        conn.executescript(SCHEMA)
    conn.close()
    return path