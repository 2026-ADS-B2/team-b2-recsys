"""Rails of the Recommended page and the sort order of Popular movies (Sprint 3 T17)."""
import pandas as pd
import pytest

from src.data.movie_filters import (
    HIGHEST_RATED,
    MOST_POPULAR,
    NEWEST,
    OLDEST,
    SORT_CHOICES,
    TITLE_AZ,
    sort_movies,
)
from src.data.rails import genre_rails


def items(n):
    return [{"movie_id": i} for i in range(1, n + 1)]


def test_rails_use_the_most_frequent_genres_and_keep_ranking_order():
    genres = {i: ["Drama"] if i % 2 else ["Comedy"] for i in range(1, 21)}
    rails = genre_rails(items(20), genres, n_rails=2, per_rail=4)
    assert [g for g, _ in rails] == ["Comedy", "Drama"]       # tie: alphabetical
    assert [i["movie_id"] for i in rails[0][1]] == [2, 4, 6, 8]


def test_a_movie_is_in_one_rail_only_and_skipped_ids_are_left_out():
    genres = {i: ["Action", "Drama"] for i in range(1, 11)}
    rails = genre_rails(items(10), genres, n_rails=2, per_rail=10, skip_ids={1, 2})
    assert len(rails) == 1                                      # everything is used by the first rail
    assert {i["movie_id"] for i in rails[0][1]} == set(range(3, 11))


def test_genres_with_too_few_movies_get_no_rail():
    genres = {1: ["Western"], 2: ["Western"], 3: ["Drama"]}
    assert genre_rails(items(3), genres, min_items=4) == []


def test_unknown_movies_and_ignored_genres_do_not_break_it():
    genres = {1: ["(no genres listed)"], 2: None}
    assert genre_rails(items(5), genres) == []


CATALOG = pd.DataFrame({
    "movie_id": [1, 2, 3, 4],
    "title": ["beta", "Alpha", "Gamma", "Delta"],
    "year": pd.array([2000, 1990, None, 2010], dtype="Int64"),
    "mean_rating": [3.0, 4.0, 5.0, 4.5],
    "n_ratings": [500, 300, 2, 40],
    "popularity_rank": [1, 2, 3, 4],
})


def ids(frame):
    return list(frame["movie_id"])


def test_sort_orders():
    assert ids(sort_movies(CATALOG.sample(frac=1, random_state=3), MOST_POPULAR)) == [1, 2, 3, 4]
    assert ids(sort_movies(CATALOG, HIGHEST_RATED)) == [4, 2, 1, 3]    # 5.0 from 2 ratings goes last
    assert ids(sort_movies(CATALOG, NEWEST)) == [4, 1, 2, 3]            # unknown year last
    assert ids(sort_movies(CATALOG, OLDEST)) == [2, 1, 4, 3]
    assert ids(sort_movies(CATALOG, TITLE_AZ)) == [2, 1, 4, 3]          # case-insensitive


def test_sort_never_drops_movies_and_rejects_unknown_choices():
    for choice in SORT_CHOICES:
        assert sorted(ids(sort_movies(CATALOG, choice))) == [1, 2, 3, 4]
    assert sort_movies(CATALOG.iloc[0:0], NEWEST).empty
    with pytest.raises(ValueError):
        sort_movies(CATALOG, "nonsense")


# --- the pages (fake catalog) ---------------------------------------------------------------------

import re

import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.helpers import movie_card_text
from tests.test_genre_filter import make_catalog


@pytest.fixture
def fake_catalog(tmp_path, monkeypatch):
    monkeypatch.setattr("src.storage.database.DB_PATH", tmp_path / "ui.db")
    monkeypatch.setattr("src.data.catalog.load_catalog", lambda *a, **k: make_catalog())
    st.cache_data.clear()
    yield
    st.cache_data.clear()


def page(name, **state):
    at = AppTest.from_file(f"../app/views/{name}.py", default_timeout=30)
    at.session_state.viewer = {"type": "guest"}
    for key, value in state.items():
        at.session_state[key] = value
    return at.run()


def test_recommended_shows_banner_only_while_no_filter_is_active(fake_catalog):
    result = {
        "items": [{"movie_id": m, "title": t, "score": 0.9, "source": "knn"}
                  for m, t in [(4, "Funny Fight"), (7, "Love Day"), (5, "Sad Story")]],
        "fallback": False, "refreshed_at": "2026-12-18T10:00:00+00:00", "ratings": {1: 5},
    }
    at = page("recommended", movie_ratings={1: 5}, recommendations=result)
    assert any(b.label == "Synopsis and trailer" for b in at.button)
    assert any("hero-title" in m.value and "Funny Fight" in m.value for m in at.markdown)

    at.multiselect(key="recommended_genres").set_value(["Drama"])
    at = at.run()
    assert not any(b.label == "Synopsis and trailer" for b in at.button)
    assert any("Results" in m.value for m in at.markdown)


def test_popular_page_sorts_and_clears_filters(fake_catalog):
    at = page("popular_movies", movie_ratings={})
    at.selectbox(key="popular_sort").set_value("Title A-Z")
    at = at.run()
    titles = [re.sub(r" \(\d{4}\)$", "", t) for t in movie_card_text(at, "movie-card-title")]
    assert titles == sorted(titles, key=str.casefold)

    at.text_input(key="popular_title_search").set_value("love")
    at = at.run()
    clear = at.button(key="popular_clear_filters")
    assert not clear.disabled
    clear.click()
    at = at.run()
    assert at.text_input(key="popular_title_search").value == ""
