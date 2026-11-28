# Movie Recommender (team B2)

## Project structure

| Folder | What goes there |
|---|---|
| `data/` | Raw and processed data, tracked by DVC (not Git) |
| `src/data/` | Data cleaning, splitting and quality scripts |
| `src/models/` | Training, evaluation and model registration |
| `api/` | FastAPI service |
| `app/` | Streamlit apps (movie app, data dashboard) |
| `docs/` | Architecture and task documentation |
| `tests/` | Unit tests |
| `reports/` | Generated reports (quality.json, metrics.json, split_sizes.json) |

## Setup

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Data

We use the [MovieLens ml-latest-small](https://grouplens.org/datasets/movielens/latest/) dataset (~100k ratings, 610 users, ~9.7k movies).
Data is versioned with **DVC** and stored on **DagsHub**: https://dagshub.com/ejakovleva/team-b2-recsys

| File | Description |
|---|---|
| `data/raw/ratings.csv` | userId, movieId, rating, timestamp |
| `data/raw/movies.csv` | movieId, title, genres |
| `data/raw/tags.csv` | user tags for movies |
| `data/raw/links.csv` | links to IMDb and TMDB ids |

### How to get the data

1. Sign up on [DagsHub](https://dagshub.com) with your GitHub account and accept the collaborator invite.
2. Copy your token: DagsHub → avatar → **Settings → Tokens**.
3. Run (once), replacing `<your-dagshub-username>` and `<your-token>`:

```
dvc remote modify origin --local auth basic
dvc remote modify origin --local user <your-dagshub-username>
dvc remote modify origin --local password <your-token>
```

4. Download the data:

```
dvc pull
```

> `--local` saves your credentials in `.dvc/config.local`, which is not committed to Git. Never commit your token.

## Train / validation / test split

The `split` stage (`src/data/split.py`) splits ratings **per user, by time**:

| Partition | File | Share | What it is |
|---|---|---|---|
| train | `data/processed/train.parquet` | ~70% | each user's earliest ratings, used for training |
| validation | `data/processed/val.parquet` | ~10% | the ratings just before test, used to tune models (e.g. k in kNN) |
| test | `data/processed/test.parquet` | ~20% | each user's latest ratings, used only for the final evaluation |

- Shares are set in `params.yaml` (`split.test_size`, `split.val_size`).
- The test partition is identical to Sprint 1, so new models can be compared with the baseline.
- Every user keeps at least one rating in train.
- Partition sizes (rows, users, movies, share, date range) are written to `reports/split_sizes.json`.

```bash
dvc repro split
```

## Data quality report 

The data quality report is generated from the processed Parquet files and saved to `reports/quality.json`.

To generate or update the report, run:

```bash
dvc repro quality
```

The report includes:
- Total number of rows.
- Number of distinct users and movies.
- Missing values per column.
- Duplicate counts.
- Rating distribution.

The quality report is integrated into the DVC pipeline as the `quality` stage.


### Validation checks

The report also contains named validation checks in `checks`, and a summary in `summary`:

| Check | Passes when |
|---|---|
| `nonempty_data` | ratings and movies both have rows |
| `required_columns` | ratings have `user_id, movie_id, rating, timestamp`; movies have `movie_id, title, year, genres` |
| `no_nulls` | no missing values in required columns (`year` may be missing, it is reported for information) |
| `valid_half_step_ratings` | every rating is between 0.5 and 5.0 in steps of 0.5 |
| `known_movie_ids` | every rated movie exists in the movie metadata |
| `unique_user_movie_ratings` | each user rated each movie at most once |
| `valid_timestamps` | timestamps are valid dates between 1995-01-01 and today |
| `min_ratings_per_user` | every user has at least `quality.min_ratings_per_user` ratings (20) |
| `min_ratings_per_movie` | every rated movie has at least `quality.min_ratings_per_movie` ratings (1) |

Each check has the form `{"passed": true/false, "details": {...}}`; `details` explains a failure
(counts and examples). `summary` holds `total`, `passed`, `failed`, `failed_checks` and `all_passed`.
Thresholds are set in `params.yaml` under `quality`. A failed check does not stop the pipeline:
it is reported so the dashboard can show it.

## Item-based kNN model

Sprint 2 recommender (`src/models/train_knn.py`, DVC stage `train_knn`). It replaces "the same popular list
for everyone" with recommendations based on the movies a viewer rated.

**How it works**

1. Each user's training ratings are centred on that user's mean; movie-movie similarity is the cosine
   similarity of these centred ratings. Similarities based on few common users are shrunk:
   `sim * common / (common + shrinkage)`.
2. Movies with at least `knn.min_item_ratings` training ratings keep their `knn.k_neighbors` most similar movies.
3. For a candidate movie, `score = Σ sim(candidate, rated movie) × (rating − global mean rating)` over the
   rated movies among its neighbours: liked movies pull similar movies up, disliked ones push them down.
4. Rated movies are excluded, the rest are sorted by score. If fewer than `n` movies get a positive score
   (e.g. the viewer only rated unknown or disliked movies), the list is filled with the most-rated movies.

Parameters live in `params.yaml` under `knn`. The defaults (`k_neighbors: 50`, `min_item_ratings: 5`,
`shrinkage: 25`) were picked on the validation partition: precision@10 ≈ 0.060 there, vs ≈ 0.045 for
"most-rated movies the user has not seen". Results on test: see "Evaluation on test" below.

```bash
dvc repro train_knn                               # trains, logs a run "item-knn" to MLflow experiment recsys
python src/models/register.py reports/knn_run.json   # registers it as movie-recommender@champion
```

`reports/knn_run.json` holds the run id. `python src/models/register.py` without an argument still registers
the Sprint 1 baseline from `reports/run.json`.

### Model contract (for the API)

Load it once at startup:

```python
import mlflow
model = mlflow.pyfunc.load_model("models:/movie-recommender@champion")   # or runs:/<run_id>/model
```

`model.predict(df)` takes a pandas DataFrame in one of two modes:

| Mode | Input columns | Use |
|---|---|---|
| **ratings** (new) | one row per rated movie: `movie_id` (int), `rating` (0.5–5, int or float), optional `n` (int, default 10), optional `user_id` (int, default 0) | ratings from the app session |
| **user** (Sprint 1 style) | one row per user: `user_id` (int), optional `n` | users from the dataset; uses their training ratings |

The mode is chosen by the presence of a `movie_id` column. Rows with the same `user_id` are one viewer.

Output: a DataFrame with one row per recommendation, best first:

| Column | Type | Meaning |
|---|---|---|
| `user_id` | int | the `user_id` from the input (0 if not given) |
| `rank` | int | 1 = best |
| `movie_id` | int | MovieLens movie id (never one of the rated movies) |
| `title` | str | title from `movies.parquet` |
| `score` | float | kNN score: higher is better, only comparable within one request, not limited to 0–1; `0.0` for fallback movies |
| `source` | str | `knn` = personalised, `popular` = fallback |

Example:

```python
import pandas as pd
session = pd.DataFrame({"movie_id": [1, 260, 2571], "rating": [5, 4.5, 2], "n": 10})
model.predict(session)   # -> Toy Story 2, Ghostbusters, Aladdin, ... (no 1, 260 or 2571)
```

The current `/recommend?user_id=...&n=...` endpoint keeps working with this model (user mode).

### Evaluation on test

DVC stage `evaluate` (`src/models/evaluate.py`) scores the kNN from `reports/knn_run.json` on the test partition:

```bash
dvc repro evaluate          # or the whole pipeline: dvc repro
dvc metrics show            # reports/metrics.json
```

- For every test user, the model gets all their ratings from before the test period (train + validation)
  and returns its top 10, without the movies they already rated.
- `precision_at_10`: share of the 10 recommendations the user actually rated in test, averaged over users.
- `recall_at_10`: share of the user's test movies that appear in their top 10, averaged over users.
- `baseline_precision_at_10`: the Sprint 1 popularity list, rebuilt from `train.parquet`, scored the same way.

| Model | precision@10 | recall@10 |
|---|---|---|
| Popularity baseline (Sprint 1) | 0.0305 | — |
| Item-based kNN | **0.0959** | 0.0552 |

610 test users, 19,940 test ratings. With train-only history (no validation ratings) the kNN gets 0.0795.

The metrics are also logged to the kNN's MLflow run, together with tags `eval.*` recording the model URI,
the split parameters and the md5 of the train/val/test files, and the file `evaluation/test_metrics.json`.
The run in `reports/knn_run.json` only exists in the MLflow store where it was trained: on another machine,
run `dvc repro -f train_knn` before `dvc repro evaluate`.

## How to start MLflow

Run these from the repository root (so MLflow finds `mlflow.db` and `mlruns/`):

```
source .venv/bin/activate
mlflow server --backend-store-uri sqlite:///mlflow.db --port 5000
```

> **Mac users:** port 5000 is used by AirPlay Receiver, so use `--port 5001` and open http://localhost:5001 instead.

Open http://localhost:5000 → experiment **recsys** shows the training runs (params, `precision_at_10`, model),
and **Models** shows `movie-recommender`.

### Build and register the model with one command

`reports/run.json` points to the MLflow run of whoever trained the model last, and that run only exists
on their laptop. So if you never trained the model yourself, `dvc repro` skips training ("didn't change")
and `register.py` fails with `Run with id=... not found`. To build everything from scratch and get
`movie-recommender@champion` locally, run:

```
./scripts/train_and_register.sh
```

It runs `dvc pull` → `dvc repro -f` (forces all stages, including training) → `python src/models/register.py`.
Then start MLflow (see above) and check **Models → movie-recommender** has the alias `champion`.

### Register the model as @champion

After `dvc repro`, register the model from the latest run (`reports/run.json`):

```
python src/models/register.py
```

This creates a new version of `movie-recommender` (version 1 the first time) and sets the alias `champion` on it.
Running it again for the same run does not create a duplicate version.
Load the model anywhere (e.g. in the API) with:

```python
import mlflow
model = mlflow.pyfunc.load_model("models:/movie-recommender@champion")
```

## How to run the movie app

The movie recommendation app first tries to get recommendations from the API at `http://localhost:8000/recommend`.

If the API is unavailable or takes longer than 3 seconds to respond, the app displays popular movies using the mock data stored in `app/mock_response.json`.

To launch the app, run the following command from the repository root:

```bash
streamlit run app/movie_app.py --server.port 8502
```

Open http://localhost:8502 in your browser.

Enter a user ID and click **Recommend** to see the recommended movies and their scores.

## How to run the project

Follow these steps from the repository root.

### 1. Install dependencies

Create and activate a virtual environment, then install the requirements:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Download the data

Make sure you have configured your DagsHub credentials as explained in the **How to get the data** section above.

Download the project data:

```bash
dvc pull
```

### 3. Run the data pipeline

Run all pipeline stages (cleaning, splitting, training and evaluation):

```bash
dvc repro
```

### 4. Start MLflow

Start the MLflow server:

```bash
source .venv/bin/activate
mlflow server --backend-store-uri sqlite:///mlflow.db --port 5000
```

Open http://localhost:5000 to access the MLflow UI (Mac: use `--port 5001`, port 5000 is taken by AirPlay).

> **First time / never trained the model?** Steps 2, 3 and 5 can be replaced by one command:
> `./scripts/train_and_register.sh`

### 5. Register the model

Open a new terminal, activate the virtual environment and run:

```bash
source .venv/bin/activate
python src/models/register.py
```

This registers the trained model as `movie-recommender` and assigns it the `champion` alias.

### 6. Start the API

Open another terminal and start the FastAPI service.

Make sure MLflow is running and the model is registered (steps 4 and 5), then run from the repository root:

```bash
source .venv/bin/activate
uvicorn api.main:app --port 8000
```

On Windows (Git Bash) activate with `source .venv/Scripts/activate`.

Check it: http://localhost:8000/health shows the model version, and http://localhost:8000/docs shows the API documentation.

The API should be available at `http://localhost:8000`.

### 7. Start the Streamlit apps

Open a new terminal, activate the virtual environment and start the movie recommendation app:

```bash
source .venv/bin/activate
streamlit run app/movie_app.py --server.port 8502
```

Open http://localhost:8502 to use the movie recommender.

### Data quality dashboard

The data dashboard displays key dataset statistics, the rating distribution, the most popular genres and data quality checks.

Make sure the data has been downloaded and the quality report has been generated with:

```bash
dvc pull
dvc repro quality
```

Start the dashboard from the repository root:

```bash
streamlit run app/dashboard.py --server.port 8501
```

Open http://localhost:8501 in your browser.

### Continuous Integration 

GitHub Actions automatically runs the test suite on every pull request and on pushes to the `main` branch.

The workflow is defined in `.github/workflows/ci.yml`.

To run the tests locally:

```bash
python -m pytest -q
```



**Important:** MLflow and the API need to keep running in their own terminals while you use the app. The movie app can still display mock recommendations if the API isn't available.


## Demo

The step-by-step demo script for the sprint review is in [`docs/demo.md`](docs/demo.md).

Quick order: `dvc repro` → MLflow (5000) → `register.py` → API (8000) → movie app (8502) → dashboard (8501).
Note: the baseline model recommends the same most popular movies to every user; personalised models come in Sprint 2.

 
