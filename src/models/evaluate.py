"""Evaluate the item-based kNN recommender on the test partition (Sprint 2 T4; T6 in Sprint 1).

Protocol (the split is per user and by time, see src/data/split.py):
- For every user in test, the model gets everything that user rated before the test period
  (train + validation ratings) and returns its top-10 movies, excluding those rated movies.
- precision@10 = (recommended movies the user rated in test) / 10, averaged over test users.
- recall@10    = (recommended movies the user rated in test) / (movies the user rated in test).
- The Sprint 1 popularity baseline (same top-10 for everyone) is rebuilt from train.parquet with
  build_ranking and scored with the same precision@10 for comparison. It is rebuilt rather than
  loaded from reports/run.json, because that run only exists in the MLflow store of whoever
  trained it last.

Results go to reports/metrics.json and to the kNN's MLflow run (metrics, plus tags saying which
model, data files and split parameters were used, and the full report as an artifact).
"""
import hashlib
import json
import os
from pathlib import Path

import mlflow
import pandas as pd
import yaml
from mlflow.exceptions import MlflowException

from src.models.train import build_ranking

DATA = Path("data/processed")
REPORTS = Path("reports")
TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
K = 10


def precision_at_k(recs: pd.DataFrame, test: pd.DataFrame, k: int = K) -> float:
    """recs: user_id, movie_id (ranked, top-k per user); test: user_id, movie_id."""
    relevant = test.groupby("user_id")["movie_id"].apply(set)
    recommended = recs.groupby("user_id")["movie_id"].apply(list)
    per_user = [
        len(set(recommended.get(user, [])[:k]) & movies) / k
        for user, movies in relevant.items()
    ]
    return float(sum(per_user) / len(per_user))


def recall_at_k(recs: pd.DataFrame, test: pd.DataFrame, k: int = K) -> float:
    """Share of each user's test movies that made it into their top-k, averaged over test users."""
    relevant = test.groupby("user_id")["movie_id"].apply(set)
    recommended = recs.groupby("user_id")["movie_id"].apply(list)
    per_user = [
        len(set(recommended.get(user, [])[:k]) & movies) / len(movies)
        for user, movies in relevant.items()
    ]
    return float(sum(per_user) / len(per_user))


def history_requests(history: pd.DataFrame, users, k: int = K) -> pd.DataFrame:
    """Model input in ratings mode: every known rating of the given users, one row per rating."""
    req = history[history["user_id"].isin(set(users))][["user_id", "movie_id", "rating"]].copy()
    req["n"] = k
    return req.reset_index(drop=True)


def load_knn(model_uri: str):
    try:
        return mlflow.pyfunc.load_model(model_uri)
    except MlflowException as err:
        raise SystemExit(
            f"Cannot load {model_uri} from {TRACKING_URI}: the run in reports/knn_run.json was "
            "trained on another machine. Retrain it locally first: dvc repro -f train_knn"
        ) from err


def baseline_recs(train: pd.DataFrame, movies: pd.DataFrame, users, min_ratings: int, k: int = K):
    """Sprint 1 popularity baseline: the same top-k movies for every user."""
    top = build_ranking(train, movies, min_ratings)["movie_id"].head(k).tolist()
    return pd.DataFrame([(u, m) for u in users for m in top], columns=["user_id", "movie_id"])


def file_md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def main() -> None:
    knn_run = json.loads((REPORTS / "knn_run.json").read_text(encoding="utf-8"))
    params = yaml.safe_load(Path("params.yaml").read_text(encoding="utf-8"))

    train = pd.read_parquet(DATA / "train.parquet")
    val = pd.read_parquet(DATA / "val.parquet")
    test = pd.read_parquet(DATA / "test.parquet")
    movies = pd.read_parquet(DATA / "movies.parquet")
    users = sorted(test["user_id"].unique())

    mlflow.set_tracking_uri(TRACKING_URI)

    knn = load_knn(knn_run["model_uri"])
    knn_recs = knn.predict(history_requests(pd.concat([train, val]), users, K))
    base_recs = baseline_recs(train, movies, users, params["train"]["min_ratings"], K)

    metrics = {
        f"precision_at_{K}": round(precision_at_k(knn_recs, test, K), 4),
        f"recall_at_{K}": round(recall_at_k(knn_recs, test, K), 4),
        f"baseline_precision_at_{K}": round(precision_at_k(base_recs, test, K), 4),
        "test_users": len(users),
        "test_ratings": len(test),
    }
    # which model and data produced these numbers
    tags = {
        "eval.model_uri": knn_run["model_uri"],
        "eval.history": "train+val",
        "eval.split_test_size": str(params["split"]["test_size"]),
        "eval.split_val_size": str(params["split"]["val_size"]),
        **{f"eval.{name}_md5": file_md5(DATA / f"{name}.parquet") for name in ("train", "val", "test")},
    }

    with mlflow.start_run(run_id=knn_run["run_id"]):
        mlflow.log_metrics(metrics)
        mlflow.set_tags(tags)
        mlflow.log_dict({"metrics": metrics, **tags}, "evaluation/test_metrics.json")

    (REPORTS / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(f"kNN run {knn_run['run_id']} on {len(users)} test users: {metrics}")


if __name__ == "__main__":
    main()
