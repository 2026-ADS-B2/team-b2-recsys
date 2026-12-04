"""Unit tests for the recommendation API (Sprint 2 T10). They use the real kNN model on a tiny dataset."""
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import app, state
from src.models.train_knn import build_model

PARAMS = {"n": 3, "k_neighbors": 5, "min_item_ratings": 1, "shrinkage": 0}


class LoadedModel:
    """Same interface as the MLflow pyfunc model the API loads at startup."""

    def __init__(self, model):
        self.model = model

    def predict(self, request: pd.DataFrame) -> pd.DataFrame:
        return self.model.predict(None, request)


class BrokenModel:
    def predict(self, request):
        raise RuntimeError("boom")


def make_model():
    # movies 1-3 are liked by the same users (a "cluster"); movies 4-6 by other users
    rows = []
    for user in (1, 2, 3):
        rows += [(user, 1, 5.0), (user, 2, 4.5), (user, 3, 5.0), (user, 4, 1.0)]
    for user in (4, 5, 6):
        rows += [(user, 4, 5.0), (user, 5, 4.5), (user, 6, 5.0), (user, 1, 1.0)]
    train = pd.DataFrame(rows, columns=["user_id", "movie_id", "rating"])
    movies = pd.DataFrame({"movie_id": range(1, 7), "title": [f"Movie {i}" for i in range(1, 7)]})
    return build_model(train, movies, PARAMS), movies


@pytest.fixture
def client():
    model, movies = make_model()
    state.update(
        model=LoadedModel(model),
        version="1",
        titles=dict(zip(movies["movie_id"], movies["title"])),
    )
    yield TestClient(app)  # no `with`: the startup that loads MLflow is not run
    state.update(model=None, version=None, titles={})


def test_health_is_available(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "model_version": "1"}


def test_ratings_return_ranked_recommendations_without_rated_movies(client):
    response = client.post("/recommend", json={"ratings": [{"movie_id": 1, "rating": 5}], "n": 3})

    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 3
    assert 1 not in {item["movie_id"] for item in items}
    assert {item["movie_id"] for item in items[:2]} == {2, 3}  # same cluster as movie 1
    scores = [item["score"] for item in items]
    assert scores == sorted(scores, reverse=True)
    assert set(items[0]) == {"movie_id", "title", "score", "source"}
    assert items[0]["title"] == f"Movie {items[0]['movie_id']}"
    assert items[0]["source"] == "knn"


def test_several_ratings_exclude_all_rated_movies(client):
    ratings = [{"movie_id": 4, "rating": 5}, {"movie_id": 5, "rating": 4.5}]

    items = client.post("/recommend", json={"ratings": ratings, "n": 4}).json()["items"]

    assert not {4, 5} & {item["movie_id"] for item in items}
    assert items[0]["movie_id"] == 6


def test_n_defaults_to_10(client):
    response = client.post("/recommend", json={"ratings": [{"movie_id": 1, "rating": 5}]})

    assert response.status_code == 200
    assert len(response.json()["items"]) == 5  # only 6 movies exist, 1 is rated


def test_n_accepts_maximum_100(client):
    response = client.post(
        "/recommend",
        json={"ratings": [{"movie_id": 1, "rating": 5}], "n": 100},
    )

    assert response.status_code == 200


def test_unknown_movie_falls_back_to_popular(client):
    response = client.post("/recommend", json={"ratings": [{"movie_id": 999, "rating": 5}], "n": 2})

    assert response.status_code == 200
    assert {item["source"] for item in response.json()["items"]} == {"popular"}


@pytest.mark.parametrize(
    "body",
    [
        {"ratings": []},
        {},
        {"ratings": [{"movie_id": 1, "rating": 0}]},
        {"ratings": [{"movie_id": 1, "rating": 5.5}]},
        {"ratings": [{"movie_id": 0, "rating": 3}]},
        {"ratings": [{"movie_id": "abc", "rating": 3}]},
        {"ratings": [{"movie_id": 1, "rating": 3}], "n": 0},
        {"ratings": [{"movie_id": 1, "rating": 3}], "n": 101},
        {"ratings": [{"movie_id": 1, "rating": 3}, {"movie_id": 1, "rating": 4}]},
    ],
)
def test_invalid_requests_are_rejected(client, body):
    assert client.post("/recommend", json=body).status_code == 422


def test_model_failure_returns_503(client):
    state["model"] = BrokenModel()

    response = client.post("/recommend", json={"ratings": [{"movie_id": 1, "rating": 5}]})

    assert response.status_code == 503
    assert "model error" in response.json()["detail"]


def test_model_not_loaded_returns_503():
    state.update(model=None)

    response = TestClient(app).post("/recommend", json={"ratings": [{"movie_id": 1, "rating": 5}]})

    assert response.status_code == 503


def test_get_recommend_for_known_user_still_works(client):
    response = client.get("/recommend", params={"user_id": 1, "n": 2})

    assert response.status_code == 200
    body = response.json()
    assert body["user_id"] == 1
    assert len(body["items"]) == 2