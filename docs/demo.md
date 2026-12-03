# Sprint 2 Demo Script (T12)

**Length:** 7 minutes · **Sprint goal:** a user can browse, search and rate movies and get **personalised recommendations** from an item-based kNN model, served by the API; the dashboard explains the data.

> Presenters are a proposal (each person shows what they built). Please confirm or swap in the group chat.
> The Sprint 1 script is in the git history of this file.

## Before the demo (15 min earlier, on the presenting laptop)

Use **Python 3.11** (same as CI). Open **5 terminal tabs**, each in the repository root with `source .venv/bin/activate`.

| Tab | Command | Check |
|---|---|---|
| 1 | `./scripts/train_and_register.sh` | ends with `movie-recommender version N is now @champion` |
| 2 | `mlflow server --backend-store-uri sqlite:///mlflow.db --port 5000` (Mac: `--port 5001`) | Model registry: `@champion` is on the **item-kNN** version |
| 3 | `uvicorn api.main:app --port 8000` | http://localhost:8000/health shows the champion version |
| 4 | `python -m streamlit run app/dashboard.py --server.port 8501` | dashboard opens without errors |
| 5 | `python -m streamlit run app/movie_app.py --server.port 8502` | movie cards with posters |

Browser tabs, in this order: GitHub Kanban → MLflow → Dashboard (8501) → API docs (8000/docs) → Movie app (8502).

## The demo, step by step

| # | Time | Part | Presenter | What to show / say |
|---|---|---|---|---|
| 0 | 0:30 | **Intro & process** | Sıla | Sprint goal; Kanban (Epics → Stories → Tasks S2 T1–T13); new workflow: feature branch → PR → review → merge into `development`, `development` → `main` at the end of the sprint. |
| 1 | 1:00 | **Data: split & validation** | Katia | `dvc.yaml`: clean → split (**train / validation / test**, by time) → quality. Validation checks and their results. |
| 2 | 1:00 | **Dashboard** | Maria | Overview KPIs, split sizes, rating trends by year, most-rated movies, rating distributions per split, long tail, genres, validation checks. Insight: train has fewer half-star ratings than validation/test (half stars were added to MovieLens later → drift over time). |
| 3 | 1:00 | **Model & MLflow** | Arina | Item-based kNN (movie-to-movie similarity from co-ratings). MLflow: params, **precision@10 = 0.096 vs 0.031 for the popularity baseline (≈3×)**, recall@10 = 0.055. Model registry: kNN is `@champion`. |
| 4 | 0:45 | **API** | Mirari | 8000/docs: `POST /recommend` with `{"ratings": [{"movie_id": 260, "rating": 5}], "n": 10}`; rated movies are never returned; `/health` shows the model version. |
| 5 | 1:15 | **Movie app** | Azucena + Mirari | Browse the catalog in popularity order (posters, IMDb links), **search** a title, **genre filter**, **pages**. Rate 3–4 sci-fi movies → **Recommend** → action/sci-fi recommendations. Refresh, rate romance movies → a **different** list. Stop the API → fallback message + popular movies. |
| 6 | 0:30 | **Catalog & end-to-end check** | Sıla | The catalog stage (T7) feeds the app; the end-to-end check (T12) found that the one-command script registered the popularity model instead of kNN, fixed before the demo. |
| 7 | 1:00 | **Wrap-up** | Sıla | What is done, what moves to Sprint 3 (e.g. monitoring & drift, Docker T13, hybrid kNN + genres for weak signals like romance), one lesson from the retro. |

## Talking points (if asked)

- **Why is the romance list less "romantic"?** kNN uses co-ratings, not genres. With 610 users, people who rate romance also rate popular 90s classics, so the signal is weaker (lower match scores) and drifts to popular movies → idea for Sprint 3: hybrid model with genres.
- **Genre filter with two genres** shows movies of *either* genre (OR), e.g. Shrek is tagged Romance.

## If something goes wrong

- **Recommendations look the same for everyone:** the champion is the popularity model. Run `python src/models/register.py reports/knn_run.json` and restart the API.
- **`address already in use` on port 8000:** an old API is still running → `lsof -ti:8000 | xargs kill`.
- **API not running:** the movie app shows a message and popular movies; say so and show the fallback on purpose.
- **MLflow does not open on Mac:** port 5000 is taken by AirPlay Receiver, use `--port 5001`.
- **`pip install` fails building `cryptography` / `tomllib` not found:** the environment is not Python 3.11 on the native architecture (e.g. an Intel Anaconda on Apple Silicon). Recreate it: `uv venv --python cpython-3.11-macos-aarch64-none .venv`, then `uv pip install -r requirements.txt`.
- **Dashboard shows a parquet/pyarrow error:** Streamlit is running from another Python; start it with `python -m streamlit run ...` inside the activated `.venv`.

## Rehearsal checklist

- [ ] #162, #163, #164 merged into `development` ✅
- [ ] `@champion` is the item-kNN version on the presenting laptop
- [ ] Each presenter ran their part once; the whole demo fits in 7 minutes
- [ ] Year axis in "Rating trends by year" shows 1994, not 1.994
- [ ] Kanban up to date; `development` merged into `main` after the review
