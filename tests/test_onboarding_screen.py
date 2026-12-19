"""Tests for the first-use rating screen (Sprint 3 T14)."""
import re
import html
import numpy as np
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src.data.onboarding import (
    HIGHEST_RATED,
    onboarding_movies,
    onboarding_progress,
    sort_onboarding_movies,
)

GENRES = ["Action", "Comedy", "Drama", "Horror", "Romance", "Sci-Fi", "Western"]


def make_catalog(n=40):
    """n movies; movie i has genre GENRES[i % 7], popularity_rank i, and a mean rating that
    does not follow popularity (so the two sort orders differ)."""
    ids = list(range(1, n + 1))
    return pd.DataFrame({
        "movie_id": ids,
        "title": [f"Movie {i}" for i in ids],
        "year": pd.array([1990 + i % 5 for i in ids], dtype="Int64"),
        "genres": [np.array([GENRES[i % 7]], dtype=object) for i in ids],
        "n_ratings": [1000 - i for i in ids],
        "mean_rating": [round(3.0 + (i * 7 % 20) / 10, 2) for i in ids],
        "popularity_rank": ids,
        "imdb_id": [None] * n,
        "imdb_url": [None] * n,
        "tmdb_url": [None] * n,
        "image_url": [None] * n,
    })


# --- sorting and progress -----------------------------------------------------------------------

def test_default_sort_is_most_popular_first():
    shuffled = make_catalog(6).sample(frac=1, random_state=1)
    assert list(sort_onboarding_movies(shuffled)["movie_id"]) == [1, 2, 3, 4, 5, 6]


def test_sort_by_highest_average_rating_breaks_ties_by_number_of_ratings():
    movies = pd.DataFrame({
        "movie_id": [1, 2, 3, 4],
        "popularity_rank": [1, 2, 3, 4],
        "mean_rating": [3.5, 4.8, 4.8, 2.0],
        "n_ratings": [500, 10, 90, 300],
    })
    out = sort_onboarding_movies(movies, HIGHEST_RATED)
    assert list(out["movie_id"]) == [3, 2, 1, 4]


def test_highest_average_rating_puts_movies_with_few_ratings_last():
    movies = pd.DataFrame({
        "movie_id": [1, 2, 3],
        "popularity_rank": [1, 2, 3],
        "mean_rating": [5.0, 3.9, 4.2],
        "n_ratings": [2, 150, 40],          # movie 1: a 5.0 from only two ratings
    })
    assert list(sort_onboarding_movies(movies, HIGHEST_RATED)["movie_id"]) == [3, 2, 1]


def test_onboarding_keeps_the_whole_catalog_with_the_picks_first():
    movies = sort_onboarding_movies(onboarding_movies(make_catalog()))

    assert len(movies) == 40                                     # nothing is cut off
    assert movies["onboarding_pick"].sum() == 30
    assert movies["onboarding_pick"].head(30).all()              # the 30 picks come first
    # picks are round-robin over genres, so pick 35 comes before non-picks 30-34
    assert list(movies["movie_id"].iloc[27:32]) == [28, 29, 35, 30, 31]


def test_continue_needs_five_distinct_rated_movies():
    assert onboarding_progress({}) == (0, False)
    assert onboarding_progress({1: 5, 2: 4, 3: 3, 4: 1}) == (4, False)
    assert onboarding_progress({1: 5, 2: 4, 3: 3, 4: 1, 5: 2}) == (5, True)
    assert onboarding_progress({i: 4 for i in range(1, 9)}) == (8, True)


# --- the real app, with a fake catalog --------------------------------------------------------

@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr("src.storage.database.DB_PATH", tmp_path / "ui.db")
    monkeypatch.setattr("src.data.catalog.load_catalog", lambda *a, **k: make_catalog())
    # Continue requests recommendations (S3 T15): never call a real API from tests
    monkeypatch.setattr(
        "app.recommendations.fetch_recommendations",
        lambda ratings, n=100, **k: [{"movie_id": 40, "title": "Movie 40", "score": 0.9, "source": "knn"}],
    )
    st.cache_data.clear()                    # the pages cache the catalog for the whole process
    at = AppTest.from_file("../app/movie_app.py", default_timeout=30)
    at.session_state.viewer = {"type": "guest"}
    at.session_state.movie_ratings = {}
    yield at.run()
    st.cache_data.clear()


def texts(at):
    return [m.value for m in at.markdown]


def card_titles(at):
    titles = []
    for element in at.markdown:
        match = re.search(
            r'<div class="movie-card-title">(.*?)</div>',
            element.value,
        )
        if match:
            title = html.unescape(match.group(1))
            title = re.sub(r" \(\d{4}\)$", "", title)
            titles.append(title)
    return titles

def continue_button(at):
    return at.button(key="onboarding_continue")


def test_new_viewer_sees_the_welcome_screen_and_not_the_app(app):
    assert any("Welcome to the Movie Recommender! First, rate at least 5 movies" in t
               for t in texts(app))
    assert [t.value for t in app.title] == ["Welcome! 🎬"]
    assert "Recommended" not in [t.value for t in app.title]
    assert continue_button(app).disabled


def test_screen_shows_the_selection_most_popular_first_with_pages(app):
    titles = card_titles(app)
    assert len(titles) == 15                                     # first page of 30
    ranks = [int(t.split()[-1]) for t in titles]
    assert ranks == sorted(ranks)
    assert any("40 movies · page 1 of 3 · the first 30 are popular picks" in c.value
               for c in app.caption)

    app.button(key="onboarding_next").click()
    app = app.run()
    assert len(card_titles(app)) == 15
    assert not set(card_titles(app)) & set(titles)


def test_search_finds_movies_outside_the_popular_picks(app):
    app.text_input(key="onboarding_title_search").set_value("Movie 38")
    app = app.run()
    assert card_titles(app) == ["Movie 38"]                      # 38 is not one of the 30 picks


def test_sorting_and_filters_work_on_the_selection(app):
    app.selectbox(key="onboarding_sort").set_value("Highest average rating")
    app = app.run()
    shown = card_titles(app)
    means = make_catalog().set_index("title")["mean_rating"]
    assert [means[t] for t in shown] == sorted((means[t] for t in shown), reverse=True)

    app.multiselect(key="onboarding_genres").set_value(["Western"])
    app = app.run()
    assert card_titles(app)
    assert all(int(t.split()[-1]) % 7 == 6 for t in card_titles(app))   # Western movies only

    app.text_input(key="onboarding_title_search").set_value("no such movie")
    app = app.run()
    assert card_titles(app) == []
    assert any("No movies match" in i.value for i in app.info)


def test_continue_stays_disabled_below_five_ratings(app):
    app.session_state.movie_ratings = {1: 5, 2: 4, 3: 4, 4: 2}
    app = app.run()

    assert continue_button(app).disabled
    assert any("4 of 5 movies rated" in p.proto.text for p in app.get("progress"))


def test_five_ratings_enable_continue_and_open_the_app(app):
    app.session_state.movie_ratings = {1: 5, 2: 4, 3: 4, 4: 2, 5: 3}
    app = app.run()
    assert not continue_button(app).disabled

    continue_button(app).click()
    app = app.run()

    assert app.session_state.onboarding_complete is True
    assert "Recommended" in [t.value for t in app.title]
    assert not any("Welcome to the Movie Recommender" in t for t in texts(app))


def test_logging_out_clears_the_onboarding_state(app):
    app.session_state.movie_ratings = {i: 4 for i in range(1, 6)}
    app = app.run()
    continue_button(app).click()
    app = app.run()

    next(b for b in app.sidebar.button if b.label == "Leave guest mode").click()
    app = app.run()

    assert "onboarding_complete" not in app.session_state
