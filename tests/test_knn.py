"""Unit tests for the Sprint 2 T3 item-based kNN model."""
import pandas as pd

from src.models.train_knn import build_model

PARAMS = {"n": 3, "k_neighbors": 5, "min_item_ratings": 1, "shrinkage": 0}


def make_data():
    # movies 1-3 are liked by the same users (a "cluster"); movies 4-6 by other users
    rows = []
    for user in (1, 2, 3):
        rows += [(user, 1, 5.0), (user, 2, 4.5), (user, 3, 5.0), (user, 4, 1.0)]
    for user in (4, 5, 6):
        rows += [(user, 4, 5.0), (user, 5, 4.5), (user, 6, 5.0), (user, 1, 1.0)]
    train = pd.DataFrame(rows, columns=["user_id", "movie_id", "rating"])
    movies = pd.DataFrame({"movie_id": range(1, 7), "title": [f"Movie {i}" for i in range(1, 7)]})
    return train, movies


def test_ratings_mode_recommends_similar_movies_first_and_excludes_rated():
    train, movies = make_data()
    model = build_model(train, movies, PARAMS)

    recs = model.predict(None, pd.DataFrame({"movie_id": [1], "rating": [5.0]}))

    assert 1 not in set(recs["movie_id"])
    assert set(recs["movie_id"].head(2)) == {2, 3}          # same cluster as movie 1
    assert list(recs["rank"]) == list(range(1, len(recs) + 1))
    assert recs["score"].is_monotonic_decreasing


def test_integer_ratings_and_n_are_accepted():
    train, movies = make_data()
    model = build_model(train, movies, PARAMS)

    recs = model.predict(None, pd.DataFrame({"movie_id": [4, 5], "rating": [5, 4], "n": [2, 2]}))

    assert len(recs) == 2
    assert not {4, 5} & set(recs["movie_id"])
    assert recs.loc[0, "movie_id"] == 6


def test_user_mode_uses_training_history_and_excludes_it():
    train, movies = make_data()
    model = build_model(train, movies, {**PARAMS, "n": 2})

    recs = model.predict(None, pd.DataFrame({"user_id": [1]}))

    assert set(recs["user_id"]) == {1}
    assert not set(recs["movie_id"]) & set(train[train["user_id"] == 1]["movie_id"])


def test_no_positive_signal_falls_back_to_popular_movies():
    train, movies = make_data()
    model = build_model(train, movies, PARAMS)

    recs = model.predict(None, pd.DataFrame({"movie_id": [999], "rating": [5.0]}))  # unknown movie

    assert len(recs) == 3
    assert set(recs["source"]) == {"popular"}
    assert (recs["score"] == 0).all()
