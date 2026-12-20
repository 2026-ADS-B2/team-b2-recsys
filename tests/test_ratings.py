"""Tests for saved ratings of registered viewers (Sprint 3 T5)."""
import pytest

from app.ratings_state import load_viewer_ratings, record_rating
from src.storage.database import init_db
from src.storage.ratings import RatingError, get_ratings, save_rating
from src.storage.users import register_user


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    monkeypatch.setattr("src.storage.database.DB_PATH", path)
    init_db(path)
    return path


def account(user_id):
    return {"type": "account", "user_id": user_id, "username": f"user{user_id}"}


GUEST = {"type": "guest"}


def test_new_rating_is_saved(db):
    anna = register_user("anna", "password123")

    save_rating(anna, 10, 4)

    assert get_ratings(anna) == {10: 4}


def test_rating_again_updates_instead_of_duplicating(db):
    anna = register_user("anna", "password123")

    save_rating(anna, 10, 4)
    save_rating(anna, 10, 2)

    assert get_ratings(anna) == {10: 2}


def test_accounts_cannot_see_each_others_ratings(db):
    anna = register_user("anna", "password123")
    boris = register_user("boris", "password123")

    save_rating(anna, 10, 5)
    save_rating(boris, 10, 1)
    save_rating(anna, 10, 2)

    assert get_ratings(anna) == {10: 2}
    assert get_ratings(boris) == {10: 1}


def test_ratings_survive_app_restart(db):
    anna = register_user("anna", "password123")
    save_rating(anna, 10, 3)

    init_db(db)  # app starts again

    assert get_ratings(anna) == {10: 3}


@pytest.mark.parametrize("bad_rating", [0, 6, 3.5, "4", None, True])
def test_invalid_rating_is_rejected(db, bad_rating):
    anna = register_user("anna", "password123")

    with pytest.raises(RatingError):
        save_rating(anna, 10, bad_rating)
    assert get_ratings(anna) == {}


def test_unknown_movie_is_rejected(db):
    anna = register_user("anna", "password123")

    with pytest.raises(RatingError):
        save_rating(anna, 999, 4, known_movie_ids={10, 20})
    with pytest.raises(RatingError):
        save_rating(anna, 0, 4)


def test_account_ratings_are_loaded_after_login(db):
    anna = register_user("anna", "password123")
    save_rating(anna, 10, 5)
    session = {}  # a fresh browser session after logging in

    assert load_viewer_ratings(account(anna), session) == {10: 5}


def test_account_rating_is_saved_and_guest_rating_is_not(db):
    anna = register_user("anna", "password123")
    anna_session, guest_session = {}, {}
    load_viewer_ratings(account(anna), anna_session)
    load_viewer_ratings(GUEST, guest_session)

    record_rating(10, 4, viewer=account(anna), session=anna_session)
    record_rating(20, 3, viewer=GUEST, session=guest_session)

    assert get_ratings(anna) == {10: 4}
    assert guest_session["movie_ratings"] == {20: 3}  # kept in the session only


def test_switching_account_loads_only_that_accounts_ratings(db):
    anna = register_user("anna", "password123")
    boris = register_user("boris", "password123")
    save_rating(anna, 10, 5)
    session = {}

    load_viewer_ratings(account(anna), session)
    session.pop("movie_ratings")  # log out clears the session ratings
    assert load_viewer_ratings(account(boris), session) == {}

def test_get_ratings_keeps_rating_order(db):
    """Oldest rating first; re-rating a movie moves it to the end (S3 T10)."""
    anna = register_user("anna", "password123")
    save_rating(anna, 30, 4)
    save_rating(anna, 10, 3)
    save_rating(anna, 20, 5)
    save_rating(anna, 30, 1)

    assert list(get_ratings(anna)) == [10, 20, 30]


def test_quick_ratings_keep_their_order(db):
    """Ratings saved within the same millisecond still keep the click order."""
    anna = register_user("anna", "password123")
    for movie_id in [2571, 356, 296, 1]:
        save_rating(anna, movie_id, 4)

    assert list(get_ratings(anna)) == [2571, 356, 296, 1]
