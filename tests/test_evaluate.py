"""Unit tests for the Sprint 2 T4 evaluation helpers."""
import pandas as pd

from src.models.evaluate import (
    baseline_recs,
    history_requests,
    precision_at_k,
    recall_at_k,
)


def test_recall_at_k_divides_by_the_users_test_movies():
    recs = pd.DataFrame({"user_id": [1, 1, 2, 2], "movie_id": [10, 11, 10, 11]})
    test = pd.DataFrame({"user_id": [1, 1, 1, 1, 2], "movie_id": [10, 11, 12, 13, 99]})

    # user 1: 2 of 4 test movies recommended -> 0.5; user 2: 0 of 1 -> 0.0; average 0.25
    assert recall_at_k(recs, test, k=2) == 0.25
    # precision for the same data: user 1 2/2, user 2 0/2 -> 0.5
    assert precision_at_k(recs, test, k=2) == 0.5


def test_users_without_recommendations_count_as_zero():
    recs = pd.DataFrame({"user_id": [1], "movie_id": [10]})
    test = pd.DataFrame({"user_id": [1, 2], "movie_id": [10, 20]})

    assert recall_at_k(recs, test, k=1) == 0.5


def test_history_requests_keep_only_test_users_ratings():
    history = pd.DataFrame({
        "user_id": [1, 1, 2, 3], "movie_id": [10, 11, 10, 12],
        "rating": [5.0, 3.0, 4.0, 2.0], "timestamp": [0, 1, 2, 3],
    })

    req = history_requests(history, users=[1, 3], k=7)

    assert list(req.columns) == ["user_id", "movie_id", "rating", "n"]
    assert sorted(req["user_id"]) == [1, 1, 3]
    assert set(req["n"]) == {7}


def test_baseline_gives_everyone_the_same_top_movies():
    train = pd.DataFrame({
        "user_id": [1, 2, 1, 2, 3],
        "movie_id": [10, 10, 20, 20, 30],
        "rating": [3.0, 3.0, 5.0, 4.0, 5.0],
    })
    movies = pd.DataFrame({"movie_id": [10, 20, 30], "title": ["A", "B", "C"]})

    recs = baseline_recs(train, movies, users=[1, 2], min_ratings=2, k=2)

    assert recs[recs["user_id"] == 1]["movie_id"].tolist() == [20, 10]
    assert recs[recs["user_id"] == 2]["movie_id"].tolist() == [20, 10]
