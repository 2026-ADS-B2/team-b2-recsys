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
    save_rating(boris, 20, 1)

    assert get_ratings(anna) == {10: 5}
    assert get_ratings(boris) == {20: 1}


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


# --- removing a rating and the star widgets (stars clicked again, details window) ---

def test_removed_rating_is_deleted_from_the_database(db):
    from src.storage.ratings import delete_rating

    anna = register_user("anna", "password123")
    save_rating(anna, 10, 4)
    save_rating(anna, 20, 2)

    delete_rating(anna, 10)
    delete_rating(anna, 99)       # a movie that was never rated: nothing happens

    assert get_ratings(anna) == {20: 2}


def test_removing_a_rating_keeps_the_other_account_untouched(db):
    from app.ratings_state import remove_rating

    anna = register_user("anna", "password123")
    boris = register_user("boris", "password123")
    save_rating(anna, 10, 4)
    save_rating(boris, 10, 5)
    session = {"movie_ratings": {10: 4}}

    remove_rating(10, viewer=account(anna), session=session)

    assert session["movie_ratings"] == {}
    assert get_ratings(anna) == {}
    assert get_ratings(boris) == {10: 5}


def test_guest_removing_a_rating_only_changes_the_session(db):
    from app.ratings_state import remove_rating

    session = {"movie_ratings": {10: 4, 20: 3}}
    remove_rating(10, viewer=GUEST, session=session)
    assert session["movie_ratings"] == {20: 3}


def test_star_change_saves_changes_and_removes(db):
    from app.ratings_state import apply_star_change

    anna = register_user("anna", "password123")
    session = {}

    assert apply_star_change(10, 3, viewer=account(anna), session=session)       # 4 stars (widget value 3)
    assert get_ratings(anna) == {10: 4}
    assert apply_star_change(10, 0, viewer=account(anna), session=session)      # changed to 1 star
    assert get_ratings(anna) == {10: 1}
    assert apply_star_change(10, None, viewer=account(anna), session=session)   # selected star clicked again
    assert get_ratings(anna) == {} and session["movie_ratings"] == {}


def test_failed_save_is_reported_and_the_stars_go_back_to_the_saved_rating(db):
    from app.ratings_state import apply_star_change, show_saved_stars

    anna = register_user("anna", "password123")
    session = {"movie_ratings": {10: 4}}
    show_saved_stars("rating_10", 10, session=session)
    session["rating_10"] = 98              # the viewer clicked a star the database refuses

    ok = apply_star_change(10, 99, viewer=account(anna), session=session)   # 100 stars: invalid

    assert ok is False
    assert session["movie_ratings"] == {10: 4}
    assert show_saved_stars("rating_10", 10, session=session) == 3          # forced back to the saved 4 stars
    assert session["rating_10"] == 3


def test_show_saved_stars_forces_the_saved_value_under_one_fixed_key():
    from app.ratings_state import show_saved_stars

    session = {"movie_ratings": {}}
    assert show_saved_stars("rating_7", 7, session=session) is None
    assert "rating_7" not in session                       # nothing to force for an unrated movie

    session["movie_ratings"][7] = 5                        # rated somewhere else (e.g. the details window)
    assert show_saved_stars("rating_7", 7, session=session) == 4
    assert session["rating_7"] == 4

    session["rating_7"] = 1                                # an old value comes back from a stale widget
    show_saved_stars("rating_7", 7, session=session)
    assert session["rating_7"] == 4

    del session["movie_ratings"][7]                        # the rating was removed somewhere else
    assert show_saved_stars("rating_7", 7, session=session) is None
    assert session["rating_7"] is None
    assert [k for k in session if k != "movie_ratings"] == ["rating_7"]     # the key never changed


def test_show_saved_stars_assigns_even_when_the_value_looks_equal():
    """After the viewer changed page the widget is created again; a value that was merely already there is not
    sent to the browser (the stars came back empty), so it must be assigned again, not only when it differs."""
    from app.ratings_state import show_saved_stars

    class RecordingSession(dict):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.assigned = []

        def __setitem__(self, key, value):
            self.assigned.append(key)
            super().__setitem__(key, value)

    session = RecordingSession({"movie_ratings": {7: 3}, "rating_7": 2})     # leftover value equal to the saved one
    assert show_saved_stars("rating_7", 7, session=session) == 2
    assert session.assigned == ["rating_7"]
