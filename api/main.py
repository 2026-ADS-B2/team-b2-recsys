import os
from contextlib import asynccontextmanager
from pathlib import Path

import mlflow
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from mlflow import MlflowClient
from pydantic import BaseModel, Field, field_validator

MOVIES_PATH = Path("data/processed/movies.parquet")
# Same default as src/models/train.py and register.py, so run from the repo root
TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
MODEL_NAME = "movie-recommender"
ALIAS = "champion"

MAX_N = 100  # upper limit for the number of recommendations per request

state = {"model": None, "version": None, "titles": {}}


class RatedMovie(BaseModel):
    movie_id: int = Field(..., ge=1)
    rating: float = Field(..., ge=0.5, le=5.0)


class RecommendRequest(BaseModel):
    """Ratings of the current app session, e.g. {"ratings": [{"movie_id": 1, "rating": 4}], "n": 10}."""

    ratings: list[RatedMovie] = Field(..., min_length=1)
    n: int = Field(10, ge=1, le=MAX_N)

    @field_validator("ratings")
    @classmethod
    def movies_are_unique(cls, ratings):
        ids = [r.movie_id for r in ratings]
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        if duplicates:
            raise ValueError(f"each movie can be rated only once, duplicated movie_id: {duplicates}")
        return ratings


def to_items(prediction: pd.DataFrame) -> list[dict]:
    """Model output -> API items. `source` is "knn" (personalised) or "popular" (fallback) for the kNN model."""
    has_source = "source" in prediction.columns
    items = []
    for row in prediction.itertuples():
        movie_id = int(row.movie_id)
        item = {
            "movie_id": movie_id,
            "title": state["titles"].get(movie_id, str(movie_id)),
            "score": round(float(row.score), 4),
        }
        if has_source:
            item["source"] = str(row.source)
        items.append(item)
    return items


def predict(request: pd.DataFrame) -> pd.DataFrame:
    if state["model"] is None:
        raise HTTPException(status_code=503, detail="model is not loaded")
    try:
        return state["model"].predict(request)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"model error: {exc}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once at startup: load titles and the model
    movies = pd.read_parquet(MOVIES_PATH, columns=["movie_id", "title"])
    state["titles"] = dict(zip(movies["movie_id"].astype(int), movies["title"]))

    mlflow.set_tracking_uri(TRACKING_URI)
    version = MlflowClient().get_model_version_by_alias(MODEL_NAME, ALIAS).version
    state["version"] = str(version)
    state["model"] = mlflow.pyfunc.load_model(f"models:/{MODEL_NAME}@{ALIAS}")
    yield


app = FastAPI(title="Movie Recommender API", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "model_version": state["version"]}


@app.get("/recommend")
def recommend(user_id: int = Query(..., ge=1), n: int = Query(10, ge=1, le=MAX_N)):
    """Recommendations for a known MovieLens user (uses that user's training ratings)."""
    request = pd.DataFrame({"user_id": [user_id], "n": [n]}).astype("int64")
    return {"user_id": user_id, "items": to_items(predict(request))}


@app.post("/recommend")
def recommend_from_ratings(body: RecommendRequest):
    """Recommendations from the movies rated in the current session. Rated movies are never returned."""
    request = pd.DataFrame(
        {
            "movie_id": [r.movie_id for r in body.ratings],
            "rating": [r.rating for r in body.ratings],
            "n": body.n,
        }
    )
    items = to_items(predict(request))
    rated = {r.movie_id for r in body.ratings}
    # the model already excludes rated movies; this keeps the API contract even for another model
    return {"items": [item for item in items if item["movie_id"] not in rated]}