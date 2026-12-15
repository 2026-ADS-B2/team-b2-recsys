"""Saved movie ratings for registered viewers (Sprint 3 T5).

Every read and write takes the user id of the logged-in account, so one account
can never see or change another account's ratings. Guest ratings never come here:
they stay in the Streamlit session only.
"""
from src.storage.database import connect

RATING_MIN = 1
RATING_MAX = 5


class RatingError(ValueError):
    """The movie id or rating value is not valid."""


def validate_rating(movie_id, rating, known_movie_ids=None) -> None:
    """Raise RatingError unless movie_id is a known movie and rating is a whole 1-5 star value."""
    if isinstance(movie_id, bool) or not isinstance(movie_id, int) or movie_id < 1:
        raise RatingError(f"Invalid movie id: {movie_id!r}")
    if known_movie_ids is not None and movie_id not in known_movie_ids:
        raise RatingError(f"Unknown movie id: {movie_id}")
    if isinstance(rating, bool) or not isinstance(rating, int):
        raise RatingError(f"Rating must be a whole number of stars, got {rating!r}")
    if not RATING_MIN <= rating <= RATING_MAX:
        raise RatingError(f"Rating must be between {RATING_MIN} and {RATING_MAX}, got {rating}")


def save_rating(user_id: int, movie_id: int, rating: int, known_movie_ids=None, db_path=None) -> None:
    """Save the account's current rating for a movie: insert it, or update it if it exists."""
    validate_rating(movie_id, rating, known_movie_ids)
    conn = connect(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO ratings (user_id, movie_id, rating, updated_at)
                VALUES (?, ?, ?, strftime('%Y-%m-%d %H:%M:%f', 'now'))
                ON CONFLICT (user_id, movie_id)
                DO UPDATE SET rating = excluded.rating, updated_at = excluded.updated_at
                """,
                (user_id, movie_id, rating),
            )
    finally:
        conn.close()


def get_ratings(user_id: int, db_path=None) -> dict[int, int]:
    """Return {movie_id: rating} for this account only, oldest rating first.

    The dict keeps the order in which movies were (last) rated, so the
    "Rated by you" page can show the latest ones first (S3 T10).
    updated_at has millisecond precision, so quick ratings keep their order.
    """
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT movie_id, rating FROM ratings WHERE user_id = ? ORDER BY updated_at, movie_id",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()
    return {row["movie_id"]: row["rating"] for row in rows}