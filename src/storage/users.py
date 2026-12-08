"""Account registration for registered viewers (Sprint 3 T2).

Passwords are never stored: only a salted scrypt hash (Python standard library,
no extra dependency). Guests are not handled here, they never touch the database.
"""
import base64
import hashlib
import os
import re
import sqlite3

from src.storage.database import connect

USERNAME_MIN = 3
USERNAME_MAX = 30
PASSWORD_MIN = 8
PASSWORD_MAX = 128
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+$")

# scrypt cost parameters (about 16 MB of memory per hash)
_N, _R, _P, _DKLEN = 2**14, 8, 1, 32


class RegistrationError(Exception):
    """Registration was rejected. `messages` can be shown to the viewer as they are."""

    def __init__(self, messages):
        self.messages = list(messages)
        super().__init__("; ".join(self.messages))


def hash_password(password: str) -> str:
    """Return 'scrypt$n$r$p$salt$hash' with a fresh random salt."""
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=_DKLEN)
    return "$".join(
        [
            "scrypt",
            str(_N),
            str(_R),
            str(_P),
            base64.b64encode(salt).decode(),
            base64.b64encode(digest).decode(),
        ]
    )


def validate_registration(username: str, password: str) -> list[str]:
    """Return a list of problems (empty list = input is valid)."""
    errors = []
    username = (username or "").strip()
    password = password or ""

    if not username:
        errors.append("Please enter a username.")
    elif not USERNAME_MIN <= len(username) <= USERNAME_MAX:
        errors.append(f"Username must be {USERNAME_MIN}-{USERNAME_MAX} characters long.")
    elif not USERNAME_PATTERN.match(username):
        errors.append("Username can only contain letters, numbers, dots, dashes and underscores.")

    if not password:
        errors.append("Please enter a password.")
    elif len(password) < PASSWORD_MIN:
        errors.append(f"Password must be at least {PASSWORD_MIN} characters long.")
    elif len(password) > PASSWORD_MAX:
        errors.append(f"Password must be at most {PASSWORD_MAX} characters long.")

    return errors


def register_user(username: str, password: str, db_path=None) -> int:
    """Create an account and return its user id.

    Raises RegistrationError for invalid input or a username that is already taken
    (the check is case-insensitive: "Anna" and "anna" are the same username).
    """
    errors = validate_registration(username, password)
    if errors:
        raise RegistrationError(errors)

    username = username.strip()
    conn = connect(db_path)
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, hash_password(password)),
            )
        return cur.lastrowid
    except sqlite3.IntegrityError:
        raise RegistrationError(["That username is already taken. Please choose another one."])
    finally:
        conn.close()
