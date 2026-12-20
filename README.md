# Moviemap: movie recommender (team B2)

## Project structure

| Folder | What goes there |
|---|---|
| `data/` | Raw and processed data, tracked by DVC (not Git) |
| `src/data/` | Data cleaning, splitting and quality scripts |
| `src/storage/` | Local SQLite database for user accounts and ratings |
| `db/` | Local database file `recsys.db` (created on app start, not in Git or DVC) |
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

It runs `dvc pull` → `dvc repro -f` (forces all stages, including training) → `python src/models/register.py reports/knn_run.json`.
Then start MLflow (see above) and check **Model registry → movie-recommender**: the alias `champion` must be on the **item-kNN** version (logged from `train_knn.py`), not on the popularity baseline.

### Register the model as @champion

After `dvc repro`, register the **item-kNN** model (the one the API uses since Sprint 2):

```
python src/models/register.py reports/knn_run.json
```

> Without an argument, `register.py` registers `reports/run.json`, which is the **popularity baseline**. The API would still start, but every user would get the same popular movies.

This creates a new version of `movie-recommender` (version 1 the first time) and sets the alias `champion` on it.
Running it again for the same run does not create a duplicate version.
Load the model anywhere (e.g. in the API) with:

```python
import mlflow
model = mlflow.pyfunc.load_model("models:/movie-recommender@champion")
```

## Open the apps

From the repository root, activate the virtual environment and pull the project data:

```bash
source .venv/bin/activate
dvc pull
```

The project has four user-facing views:

- **Popular Movies:** Browse the catalog, search by title, filter by genre, page through movies, and rate them from 1–5 stars.
- **Recommended:** Your **top 5 movies to watch** in a big banner on top (it moves on by itself and you can skip ahead), then up to 100 recommendations ordered by score, paginated 15 per page.
- **Rated by you:** Review and update movies rated by the current viewer.
- **Data Dashboard:** Explore the dataset and its quality reports. It runs as a separate Streamlit app.

When a viewer with saved ratings logs in, the app opens straight on the Recommended page with the recommendations already loaded. Use the **Update recommendations** button on the Recommended page to refresh them from your latest ratings; the page tells you when the list was last updated and warns you when you have rated new movies since. If the recommendation service is unavailable, the app shows the popular catalog with a warning.

The movie pages can be browsed without MLflow or the API. Recommendation requests require the API to be running.


### Movie app visual design

The app is called **Moviemap** and features a cohesive, movie-focused interface built around the *Moviemap Atlas* theme. It combines warm charcoal backgrounds, cream typography, terracotta accents, dusty-blue details and gold highlights for movie ratings.

Fraunces is used for headings and Inter for body text, balancing a cinematic editorial feel with readability. The design is consistent across the sign-in screen, onboarding, Recommended, Popular Movies and Rated by You pages.

The interface includes:
- A unified top navigation bar and consistent page headings.
- Redesigned movie cards with interactive information panels.
- Shared search, genre and year filters, and pagination.
- A featured carousel highlighting the top five recommendations.
- Movie detail dialogs with additional information, synopsis and trailer links.
- Clear loading, empty and error states.

**Additional movie information:** MovieLens provides the main catalogue, ratings and genres. Optional TMDB and Wikipedia integrations enrich the experience with movie backdrops, additional details and synopsis information.

A TMDB read access token is optional. It can be configured through `.streamlit/secrets.toml` or the `TMDB_READ_ACCESS_TOKEN` environment variable. The app remains usable without it.
### Movie recommendation app

```bash
source .venv/bin/activate
streamlit run app/movie_app.py --server.port 8502
```

Open [http://localhost:8502](http://localhost:8502).

### Data dashboard

The Streamlit data dashboard provides an overview of the MovieLens dataset and its data quality.

Before starting the dashboard, make sure the data has been downloaded and the quality report has been generated:

```bash
dvc pull
dvc repro quality
```

Start the dashboard from the repository root:

```bash
source .venv/bin/activate
streamlit run app/dashboard.py --server.port 8501
```

Open [http://localhost:8501](http://localhost:8501).

The dashboard includes the following sections:

- **Dataset overview:** number of ratings, users and movies, average rating, dataset sparsity and rating date range.
- **Data splits:** sizes and proportions of the training, validation and test sets, with rating statistics for each split.
- **Rating analysis:** rating counts and percentages, yearly rating trends and user activity.
- **Movie popularity:** most-rated movies, rating-count groups and the cumulative rating share across the movie catalog (long-tail analysis).
- **Genre analysis:** rating counts and average ratings by genre.
- **Data validation:** validation summary, individual quality checks and details of any failed checks.

The dashboard uses `reports/quality.json` for dataset statistics and quality checks, `reports/split_sizes.json` for split information, and the processed MovieLens data for the remaining analyses.

The dashboard can be run independently of MLflow and the API.

## Run with Docker

The API, the movie app and the data dashboard run together with Docker Compose. You need Docker Desktop running and the data downloaded with `dvc pull` (the containers read `data/` from your folder).

```bash
docker compose build             # build the image (again after code or requirements change)
docker compose run --rm train    # once: train the kNN model and register it as @champion
docker compose up -d             # start everything in the background
```

| Service | URL |
|---|---|
| Movie app | http://localhost:8502 |
| Data dashboard | http://localhost:8501 |
| API docs | http://localhost:8000/docs |

Stop with `docker compose down`. The model is kept in Docker volumes between restarts; `docker compose down -v` deletes it, and you then need to run `train` again. Accounts and ratings are stored in your local `db/` folder, so the same logins work with and without Docker. The TMDB token is optional: `TMDB_READ_ACCESS_TOKEN=... docker compose up -d`.

Docker keeps its own MLflow store (`mlstore` and `mlruns` volumes) because the local `mlflow.db` stores file paths from your computer, which do not exist inside the containers.

## Live demo (Hugging Face Space)

The movie app is deployed at **https://huggingface.co/spaces/ejakovleva8/moviemap**.

The Space runs `deploy/Dockerfile`: one container with the API (internal) and the movie app. The kNN model is trained and registered as `@champion` while the image is built. Render does not have DVC access, so `deploy/data/processed/` holds a snapshot of the processed data. Accounts on the live demo are temporary and reset when the Space restarts.

To update the Space after changes:

```bash
bash deploy/prepare_space.sh
hf upload ejakovleva8/moviemap build/space . --repo-type space --commit-message "Update Moviemap"
```

## Local user and rating database

Registered users and their movie ratings are stored in a local SQLite file, `db/recsys.db`.

- The movie app creates it automatically on start (`init_db()` in `src/storage/database.py`),
  so no setup is needed. Existing data is kept when the app restarts.
- The file is local to your laptop: it is listed in `.gitignore` and is not tracked by DVC.
  Each teammate has their own accounts and ratings.
- To use another location (e.g. in tests or Docker), set `RECSYS_DB_PATH=/path/to/file.db`.
- To start from an empty database, stop the app and delete the `db/` folder.

Tables:

| Table | Columns | Rules |
|---|---|---|
| `users` | `id`, `username`, `password_hash`, `onboarding_completed`, `created_at` | username is unique (case-insensitive); only a password hash is stored, never the password |
| `ratings` | `user_id`, `movie_id`, `rating`, `updated_at` | one current rating per user and movie; rating is 1–5 stars; `user_id` must exist in `users` |

Guest ratings are never written to the database; they live only in the Streamlit session.

## Accounts and guest entry

**Create account** (`app/auth.py`, `src/storage/users.py`): a new viewer chooses a username
(3-30 letters, numbers, `.`, `-` or `_`; unique, case-insensitive) and a password (8+ characters,
entered twice). The password is hashed with salted scrypt before it is stored; the plain password
is never saved. Invalid or duplicate input is rejected with a clear message.

**Log in / log out**: the entry screen has a *Log in* and a *Create account* tab. Login checks the
password against the stored hash. Every failure shows the same message ("Invalid username or
password.") so nobody can find out which usernames exist. The top bar shows who is logged in;
**Log out** clears the viewer's ratings, recommendations and page state from the session.

For other pages: call `require_viewer()` from `app/auth.py` at the top of a page script. It returns
`{"type": "account", "user_id": ..., "username": ...}`; use `user_id` to read and write that
account's saved ratings.

**Continue as guest**: a button on the entry screen lets a viewer use the app without an account.
Guest ratings live only in the current browser session and are never written to the database.
`require_viewer()` returns `{"type": "guest"}` for guests (check with `is_guest(viewer)`), so pages
must keep guest ratings in `st.session_state` and never save them under an account.
**Leave guest mode** in the top bar clears the guest's ratings and returns to the entry screen.

## First use: rate five movies

After **Log in** or **Continue as guest**, a new viewer first sees the **Welcome** screen
(`app/onboarding_screen.py`). It says: "Welcome to the Movie Recommender! First, rate at least
5 movies so that we know what you're into!"

1. The screen lists the whole catalog, 15 movies per page. The first 30 are genre-balanced
   popular picks (`select_onboarding_movies()` in `src/data/onboarding.py`); all other movies
   follow in popularity order. So a viewer can also find and rate a movie they know.
2. The viewer can search by title, filter by genre and year, and sort by **Popular picks first**
   (default) or **Highest average rating**, and move between pages. Highest average rating puts
   movies with fewer than 10 ratings last, because one or two ratings are not a reliable average.
3. The viewer rates movies with the stars on the shared movie cards. A progress bar shows
   "*n* of 5 movies rated". Only distinct movies count; changing a rating does not add one.
4. **Continue** stays disabled until at least 5 distinct movies are rated. Then it opens the app
   (Recommended, Popular movies, Rated by you).

**Continue** (`finish_onboarding()` in `app/onboarding_screen.py`, `src/storage/onboarding.py`):

| | Registered account | Guest |
|---|---|---|
| Onboarding ratings | saved in the `ratings` table (each star click saves; Continue saves any that are missing and reads them back) | kept in the browser session only |
| "Onboarding done" | `users.onboarding_completed = 1`, set **only after** at least 5 ratings are saved | this browser session only |
| Next login / next visit | skips the Welcome screen and opens Recommended | Welcome screen again after leaving guest mode |
| Save fails | stays on the Welcome screen with an error; can try again | — |

After a successful Continue the app asks the recommendation API for the first list, using the
onboarding ratings, and opens **Recommended**. Rated movies are never in that list. If the API is
unavailable, the viewer gets the usual fallback: **Popular movies** with a warning.

**Entry flow in short:** entry screen (log in / create account / guest) → Welcome screen
(new viewers only, rate 5+) → Continue → Recommended.

## Saved ratings: account vs guest

| | Registered account | Guest |
|---|---|---|
| Where ratings are kept | `ratings` table in `db/recsys.db` | current browser session only |
| After logging out / closing the tab | kept | lost |
| After restarting the app | kept, loaded again after login | lost |
| Visible to other viewers | no, every read and write is scoped to the account's `user_id` | no |

Rating the same movie again **updates** the saved rating instead of adding a second one
(one current rating per account and movie). Ratings must be whole stars from 1 to 5 for a
movie that exists in the catalog; anything else is rejected.

For developers (`src/storage/ratings.py`, `app/ratings_state.py`):

- `save_rating(user_id, movie_id, rating)` inserts or updates; `get_ratings(user_id)` returns
  `{movie_id: rating}` for that account only.
- In a page script, call `load_viewer_ratings(viewer)` once after `require_viewer()`, then
  `record_rating(movie_id, rating, known_movie_ids, viewer)` when stars change. It saves to the
  database for accounts and keeps guest ratings in `st.session_state.movie_ratings` only.

## Optional: run the model and API services

These services are for model and API development; they are not required to browse movies or use the dashboard. Follow these steps from the repository root when you need the backend.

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
python src/models/register.py reports/knn_run.json
```

This registers the item-kNN model as `movie-recommender` and assigns it the `champion` alias.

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

If you are following the full backend workflow, open a new terminal, activate the virtual environment and start the movie browser:

```bash
source .venv/bin/activate
streamlit run app/movie_app.py --server.port 8502
```

### Data quality dashboard

To start the data dashboard, run the following command from the repository root:

```bash
streamlit run app/dashboard.py --server.port 8501
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

For a description of the dashboard features and its data requirements, see [Data dashboard](#data-dashboard) in the **Open the apps** section.

### Continuous Integration 

GitHub Actions automatically runs the test suite on every pull request and on pushes to the `main` branch.

The workflow is defined in `.github/workflows/ci.yml`.

To run the tests locally:

```bash
python -m pytest -q
```

To run the tests for user accounts, ratings, and onboarding:

```bash
python -m pytest -q tests/test_users.py tests/test_ratings.py tests/test_database.py tests/test_onboarding_save.py tests/test_onboarding_screen.py
```



**Important:** The movie browser and data dashboard can run without MLflow or the API. Start those services only when working on model or API functionality. To get recommendations in the movie app, the API must be running (step 6).

### Data sources

Ratings, genres and titles come from MovieLens; extra movie facts and pictures from TMDB; the fallback synopsis from Wikipedia.
OMDb is not used. This product uses the TMDB API but is not endorsed or certified by TMDB.
