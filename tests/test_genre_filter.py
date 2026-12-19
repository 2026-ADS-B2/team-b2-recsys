"""Tests for the shared genre filter on every movie list (Sprint 3 T12)."""
import re
import html
import numpy as np
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src.data.movie_filters import (
    available_genres,
    filter_items,
    filter_movies,
    genre_matches,
)
from src.data.onboarding import select_onboarding_movies

GENRES = {
    1: ["Action", "Sci-Fi"],
    2: ["Comedy"],
    3: ["Drama", "Romance"],
    4: ["Action", "Comedy"],
    5: ["Drama"],
    6: ["Horror"],
    7: ["Comedy", "Romance"],
    8: ["Sci-Fi"],
}


def make_catalog():
    ids = list(GENRES)
    return pd.DataFrame({
        "movie_id": ids,
        "title": ["Alien Star", "Funny Day", "Love Story", "Funny Fight",
                  "Sad Story", "Night Scream", "Love Day", "Star Trip"],
        "year": [2000 + i for i in ids],
        "genres": [np.array(GENRES[i], dtype=object) for i in ids],   # arrays, like the parquet
        "n_ratings": [100 - i for i in ids],
        "mean_rating": [4.0] * len(ids),
        "popularity_rank": ids,
        "imdb_id": [None] * len(ids),
        "imdb_url": [None] * len(ids),
        "tmdb_url": [None] * len(ids),
        "image_url": [None] * len(ids),
    })


# --- the filter rules -------------------------------------------------------------------------

def test_one_genre_keeps_only_movies_with_it():
    out = filter_movies(make_catalog(), genres=["Comedy"])
    assert list(out["movie_id"]) == [2, 4, 7]


def test_several_genres_keep_movies_with_any_of_them():
    out = filter_movies(make_catalog(), genres=["Horror", "Sci-Fi"])
    assert list(out["movie_id"]) == [1, 6, 8]


def test_genre_combines_with_title_search_and_keeps_the_list_order():
    catalog = make_catalog().iloc[::-1]          # e.g. "latest rated first"
    out = filter_movies(catalog, query="funny", genres=["Comedy", "Drama"])
    assert list(out["movie_id"]) == [4, 2]


def test_no_search_and_no_genres_leave_the_list_unchanged():
    catalog = make_catalog()
    pd.testing.assert_frame_equal(filter_movies(catalog), catalog)


def test_genre_choices_are_the_genres_of_the_current_list():
    catalog = make_catalog()
    assert available_genres(catalog[catalog["movie_id"].isin([2, 3])]["genres"]) == [
        "Comedy", "Drama", "Romance"]
    assert available_genres([]) == []


def test_movies_without_genres_are_hidden_only_while_a_genre_is_selected():
    assert genre_matches(None, [])
    assert not genre_matches(None, ["Drama"])
    assert genre_matches(np.array(["Drama"]), ["Drama", "Comedy"])


def test_api_items_are_filtered_by_their_catalog_genres():
    genres_by_id = make_catalog().set_index("movie_id")["genres"]
    items = [{"movie_id": m, "title": t} for m, t in [(7, "Love Day"), (3, "Love Story"),
                                                      (99, "Not In Catalog"), (2, "Funny Day")]]

    assert filter_items(items, genres_by_id, genres=["Romance"]) == items[:2]
    assert filter_items(items, genres_by_id, query="day", genres=["Comedy"]) == [items[0], items[3]]
    assert filter_items(items, genres_by_id) == items


def test_onboarding_genre_filter_does_not_change_which_movies_are_picked():
    catalog = make_catalog()
    picked = select_onboarding_movies(catalog, n=4)
    comedy = select_onboarding_movies(catalog, n=4, genres=["Comedy"])

    assert set(comedy["movie_id"]) <= set(picked["movie_id"])
    assert all("Comedy" in g for g in comedy["genres"])
    assert list(comedy["movie_id"]) == [m for m in picked["movie_id"] if "Comedy" in GENRES[m]]


# --- the real pages, with a fake catalog --------------------------------------------------------

@pytest.fixture
def fake_catalog(tmp_path, monkeypatch):
    monkeypatch.setattr("src.storage.database.DB_PATH", tmp_path / "ui.db")
    monkeypatch.setattr("src.data.catalog.load_catalog", lambda *a, **k: make_catalog())
    # the pages cache the catalog with st.cache_data, which lives for the whole test process:
    # start from an empty cache and do not leave this fake catalog to other tests
    st.cache_data.clear()
    yield
    st.cache_data.clear()


def page(name, **state):
    at = AppTest.from_file(f"../app/views/{name}.py", default_timeout=30)
    at.session_state.viewer = {"type": "guest"}
    for key, value in state.items():
        at.session_state[key] = value
    return at.run()


def shown_titles(at):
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

def choose(at, key, genres):
    at.multiselect(key=key).set_value(genres)
    return at.run()


def test_popular_movies_page_filters_by_any_selected_genre(fake_catalog):
    at = page("popular_movies", movie_ratings={})
    assert at.multiselect(key="popular_genres").options == [
        "Action", "Comedy", "Drama", "Horror", "Romance", "Sci-Fi"]

    at = choose(at, "popular_genres", ["Horror", "Sci-Fi"])
    assert shown_titles(at) == ["Alien Star", "Night Scream", "Star Trip"]

    at = choose(at, "popular_genres", ["Drama"])
    assert shown_titles(at) == ["Love Story", "Sad Story"]

    at.text_input(key="popular_title_search").set_value("love")
    at = at.run()
    assert shown_titles(at) == ["Love Story"]                  # Drama AND "love"

    at = choose(at, "popular_genres", [])                      # clearing genres keeps the search
    assert shown_titles(at) == ["Love Story", "Love Day"]


def test_rated_by_you_offers_only_genres_of_rated_movies(fake_catalog):
    at = page("logged_movies", movie_ratings={2: 4, 3: 5, 6: 1})
    assert at.multiselect(key="logged_genres").options == ["Comedy", "Drama", "Horror", "Romance"]

    at = choose(at, "logged_genres", ["Romance", "Horror"])
    assert shown_titles(at) == ["Night Scream", "Love Story"]        # latest rated first

    at = choose(at, "logged_genres", ["Comedy"])
    at.text_input(key="logged_title_search").set_value("love")
    at = at.run()
    assert shown_titles(at) == []
    assert any("No rated movies match" in i.value for i in at.info)


def test_recommended_filters_the_current_recommendations(fake_catalog):
    result = {
        "items": [{"movie_id": m, "title": t, "score": 1.0, "source": "knn"}
                  for m, t in [(4, "Funny Fight"), (7, "Love Day"), (5, "Sad Story")]],
        "fallback": False,
        "refreshed_at": "2026-12-18T10:00:00+00:00",
        "ratings": {1: 5},
    }
    at = page("recommended", movie_ratings={1: 5}, recommendations=result)
    assert at.multiselect(key="recommended_genres").options == [
        "Action", "Comedy", "Drama", "Romance"]

    at = choose(at, "recommended_genres", ["Comedy"])
    assert shown_titles(at) == ["Funny Fight", "Love Day"]

    at = choose(at, "recommended_genres", ["Comedy", "Drama"])
    assert shown_titles(at) == ["Funny Fight", "Love Day", "Sad Story"]


def test_changing_the_genres_goes_back_to_page_one(fake_catalog):
    at = page("popular_movies", movie_ratings={}, movie_page=1)
    at.session_state.movie_page = 2              # pretend the viewer paged forward
    at = choose(at, "popular_genres", ["Drama"])
    assert at.session_state.movie_page == 1


def test_a_selected_genre_that_left_the_list_is_dropped(fake_catalog):
    at = page("logged_movies", movie_ratings={6: 1, 2: 4})
    at = choose(at, "logged_genres", ["Horror"])
    assert shown_titles(at) == ["Night Scream"]

    at.session_state.movie_ratings = {2: 4}      # the only Horror movie is no longer rated
    at = at.run()

    assert not at.exception
    assert at.multiselect(key="logged_genres").value == []
    assert shown_titles(at) == ["Funny Day"]
