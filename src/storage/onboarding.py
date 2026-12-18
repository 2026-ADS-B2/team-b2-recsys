"""Save a registered viewer's onboarding and mark it complete (Sprint 3 T15).

Guests never come here: their onboarding ratings and completion stay in the Streamlit session.
"""
from src.storage.database import connect
from src.storage.ratings import get_ratings, save_rating

MIN_ONBOARDING_RATINGS = 5


class OnboardingError(Exception):
    """The onboarding ratings could not be saved, so onboarding is not complete."""


def complete_onboarding(
    user_id: int, ratings: dict, known_movie_ids=None, minimum: int = MIN_ONBOARDING_RATINGS, db_path=None
) -> dict[int, int]:
    """Save the account's onboarding ratings, then mark its onboarding complete.

    1. Every rating in `ratings` ({movie_id: stars}) that is not yet saved with the same value
       is saved (the star clicks normally saved them already; this repairs any that failed).
    2. The saved ratings are read back from the database.
    3. Only if at least `minimum` distinct movies are saved, users.onboarding_completed is set.

    Returns the saved ratings. Raises OnboardingError (onboarding stays incomplete) if fewer
    than `minimum` ratings are saved; RatingError / sqlite3.Error from the storage pass through.
    """
    saved = get_ratings(user_id, db_path=db_path)
    for movie_id, rating in ratings.items():
        if saved.get(int(movie_id)) != int(rating):
            save_rating(user_id, int(movie_id), int(rating), known_movie_ids, db_path=db_path)

    saved = get_ratings(user_id, db_path=db_path)
    if len(saved) < minimum:
        raise OnboardingError(
            f"Only {len(saved)} of {minimum} ratings are saved. Please rate {minimum - len(saved)} more."
        )

    conn = connect(db_path)
    try:
        with conn:
            updated = conn.execute(
                "UPDATE users SET onboarding_completed = 1 WHERE id = ?", (user_id,)
            ).rowcount
    finally:
        conn.close()
    if updated != 1:
        raise OnboardingError(f"Unknown account: {user_id}")
    return saved


def onboarding_completed(user_id: int, db_path=None) -> bool:
    """True if this account has finished onboarding (it then skips the Welcome screen)."""
    conn = connect(db_path)
    try:
        row = conn.execute("SELECT onboarding_completed FROM users WHERE id = ?", (user_id,)).fetchone()
    finally:
        conn.close()
    return bool(row and row["onboarding_completed"])
