"""Train the item-based k-nearest-neighbours recommender and log it to MLflow (Sprint 2 T3).

1. Similarities: every user's ratings are centred on that user's mean rating, then
   item-item cosine similarity is computed over the centred ratings ("adjusted cosine").
   Similarities based on few common users are shrunk: sim * common / (common + shrinkage).
2. Only movies with at least `min_item_ratings` training ratings get neighbours and can be
   recommended. For each of them the model keeps its `k_neighbors` most similar movies.
3. Scoring: for a candidate movie i and a user who rated movies j with ratings r_j,
       score(i) = sum over neighbours j of i that the user rated of  sim(i, j) * (r_j - global_mean)
   so movies similar to ones the user liked go up and movies similar to ones they disliked go down.
4. Movies the user already rated are excluded; the rest are ordered by score. If fewer than `n`
   movies get a positive score, the list is filled with the most-rated movies (source "popular").

The input/output contract is in the ItemKNNModel docstring.
"""
import json
import os
from pathlib import Path

import mlflow
import numpy as np
import pandas as pd
import yaml
from mlflow.models import ModelSignature
from mlflow.types import ColSpec, Schema

DATA = Path("data/processed")
REPORTS = Path("reports")
TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
EXPERIMENT = "recsys"
OUTPUT_COLUMNS = ["user_id", "rank", "movie_id", "title", "score", "source"]


def item_neighbors(train: pd.DataFrame, min_item_ratings: int, k_neighbors: int, shrinkage: float):
    """Return (items, neighbors, sims).

    items:     sorted movie ids that have neighbours (shape n_items)
    neighbors: indices into `items` of the k most similar movies (shape n_items x k)
    sims:      the matching similarities, best first (shape n_items x k)
    """
    counts = train.groupby("movie_id").size()
    items = np.sort(counts[counts >= min_item_ratings].index.to_numpy())
    df = train[train["movie_id"].isin(items)]
    users = np.sort(df["user_id"].unique())
    rows = np.searchsorted(users, df["user_id"].to_numpy())
    cols = np.searchsorted(items, df["movie_id"].to_numpy())
    centred = (df["rating"] - df.groupby("user_id")["rating"].transform("mean")).to_numpy()

    ratings = np.zeros((len(users), len(items)), dtype=np.float32)
    ratings[rows, cols] = centred
    rated = np.zeros_like(ratings)
    rated[rows, cols] = 1.0

    dot = ratings.T @ ratings
    norm = np.sqrt(np.diag(dot)).copy()
    norm[norm == 0] = 1.0
    sim = dot / np.outer(norm, norm)
    if shrinkage > 0:
        common = rated.T @ rated
        sim *= common / (common + shrinkage)
    np.fill_diagonal(sim, 0.0)

    k = min(k_neighbors, len(items) - 1)
    neighbors = np.argsort(-sim, axis=1, kind="stable")[:, :k].astype(np.int32)
    sims = np.take_along_axis(sim, neighbors, axis=1).astype(np.float32)
    return items, neighbors, sims


class ItemKNNModel(mlflow.pyfunc.PythonModel):
    """Item-based kNN recommender.

    Load: mlflow.pyfunc.load_model("models:/movie-recommender@champion")  (or runs:/<run_id>/model)

    Input: a DataFrame in one of two modes, chosen by the presence of a `movie_id` column.
    - ratings mode: one row per rated movie: movie_id (int), rating (0.5-5, int or float),
      optional n (int, default 10), optional user_id (int, default 0). Rows with the same
      user_id are one viewer. Use it for ratings from an app session.
    - user mode: one row per user: user_id (int), optional n. Uses the user's training
      ratings (this is what /recommend?user_id=...&n=... sends).

    Output: one row per recommendation, best first, with columns
    - user_id (int): from the input (0 if not given)
    - rank (int): 1 = best
    - movie_id (int): never one of the rated movies
    - title (str): from movies.parquet
    - score (float): higher is better, only comparable within one request; 0.0 for fallback movies
    - source (str): "knn" = personalised, "popular" = fallback when there is not enough signal

    Example: predict(pd.DataFrame({"movie_id": [1, 260, 2571], "rating": [5, 4.5, 2], "n": 10}))
    """

    def __init__(self, items, neighbors, sims, global_mean, popular, titles, user_history, default_n):
        self.items = items                  # movie ids with neighbours
        self.neighbors = neighbors          # n_items x k indices into items
        self.sims = sims                    # n_items x k similarities
        self.global_mean = float(global_mean)
        self.popular = popular              # movie ids, most-rated first (fallback)
        self.titles = titles                # movie_id -> title
        self.user_history = user_history    # user_id -> (movie_ids, ratings) from train
        self.default_n = default_n

    def recommend(self, movie_ids, ratings, n: int) -> pd.DataFrame:
        """Top-n movies for one user given the movies they rated and their ratings."""
        movie_ids = np.asarray(movie_ids, dtype=np.int64)
        ratings = np.asarray(ratings, dtype=np.float64)

        user_vector = np.zeros(len(self.items), dtype=np.float32)
        pos = np.searchsorted(self.items, movie_ids)
        known = (pos < len(self.items)) & (self.items[np.minimum(pos, len(self.items) - 1)] == movie_ids)
        user_vector[pos[known]] = ratings[known] - self.global_mean

        scores = (self.sims * user_vector[self.neighbors]).sum(axis=1)
        rated = set(movie_ids.tolist())
        order = np.argsort(-scores, kind="stable")

        recs = []
        for i in order:
            if scores[i] <= 0 or len(recs) == n:
                break
            movie = int(self.items[i])
            if movie not in rated:
                recs.append((movie, round(float(scores[i]), 4), "knn"))
        if len(recs) < n:  # not enough signal: fill with popular movies the user has not rated
            taken = rated | {m for m, _, _ in recs}
            fill = [m for m in self.popular if m not in taken][: n - len(recs)]
            recs += [(int(m), 0.0, "popular") for m in fill]

        out = pd.DataFrame(recs, columns=["movie_id", "score", "source"])
        out.insert(0, "rank", range(1, len(out) + 1))
        out.insert(2, "title", out["movie_id"].map(self.titles).fillna(""))
        return out

    def predict(self, context, model_input: pd.DataFrame, params=None) -> pd.DataFrame:
        df = model_input.copy()
        if "n" not in df:
            df["n"] = self.default_n
        df["n"] = df["n"].fillna(self.default_n).astype(int)
        if "user_id" not in df:
            df["user_id"] = 0
        df["user_id"] = df["user_id"].fillna(0).astype(int)

        results = []
        if "movie_id" in df and df["movie_id"].notna().any():
            # ratings mode: one row per rated movie, grouped by user_id
            if "rating" not in df:
                raise ValueError("ratings mode needs a 'rating' column next to 'movie_id'")
            df = df.dropna(subset=["movie_id", "rating"])
            for user, group in df.groupby("user_id", sort=False):
                recs = self.recommend(group["movie_id"], group["rating"], int(group["n"].iloc[0]))
                recs.insert(0, "user_id", user)
                results.append(recs)
        else:
            # user mode: one row per known user, use their training ratings
            for row in df.itertuples():
                movies, ratings = self.user_history.get(row.user_id, ([], []))
                recs = self.recommend(movies, ratings, row.n)
                recs.insert(0, "user_id", row.user_id)
                results.append(recs)

        if not results:
            return pd.DataFrame(columns=OUTPUT_COLUMNS)
        return pd.concat(results, ignore_index=True)[OUTPUT_COLUMNS]


def build_model(train: pd.DataFrame, movies: pd.DataFrame, params: dict) -> ItemKNNModel:
    items, neighbors, sims = item_neighbors(
        train, params["min_item_ratings"], params["k_neighbors"], params["shrinkage"]
    )
    counts = train.groupby("movie_id").size()
    popular = counts.sort_values(ascending=False, kind="stable").index.to_numpy()
    titles = dict(zip(movies["movie_id"].astype(int), movies["title"]))
    history = {
        int(user): (g["movie_id"].to_numpy(), g["rating"].to_numpy())
        for user, g in train.groupby("user_id")
    }
    return ItemKNNModel(items, neighbors, sims, train["rating"].mean(), popular, titles, history, params["n"])


def main() -> None:
    params = yaml.safe_load(Path("params.yaml").read_text(encoding="utf-8"))["knn"]
    train = pd.read_parquet(DATA / "train.parquet")
    movies = pd.read_parquet(DATA / "movies.parquet")
    model = build_model(train, movies, params)

    # No input schema on purpose: MLflow would reject e.g. integer star ratings (5 instead of 5.0)
    # or float ids; predict() converts the types itself. The output schema is fixed.
    signature = ModelSignature(
        inputs=None,
        outputs=Schema([
            ColSpec("long", "user_id"), ColSpec("long", "rank"), ColSpec("long", "movie_id"),
            ColSpec("string", "title"), ColSpec("double", "score"), ColSpec("string", "source"),
        ]),
    )
    example = pd.DataFrame({"movie_id": [1, 260, 2571], "rating": [5.0, 4.5, 2.0], "n": [10, 10, 10]})

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name="item-knn") as run:
        mlflow.log_params({
            "model_type": "item_knn",
            "n": params["n"],
            "k_neighbors": params["k_neighbors"],
            "min_item_ratings": params["min_item_ratings"],
            "shrinkage": params["shrinkage"],
            "train_rows": len(train),
            "candidate_movies": len(model.items),
        })
        mlflow.pyfunc.log_model(name="model", python_model=model, signature=signature, input_example=example)
        run_id = run.info.run_id

    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "knn_run.json").write_text(json.dumps(
        {"run_id": run_id, "experiment": EXPERIMENT, "model_uri": f"runs:/{run_id}/model"}, indent=2
    ) + "\n", encoding="utf-8")

    print(f"run {run_id}: {len(model.items)} candidate movies, k={params['k_neighbors']}")
    print("example: rated", example[["movie_id", "rating"]].to_dict("records"))
    print(model.predict(None, example)[["rank", "movie_id", "title", "score", "source"]].to_string(index=False))


if __name__ == "__main__":
    main()
