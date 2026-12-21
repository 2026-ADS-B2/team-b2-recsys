"""Tests for the release-year filter on every movie list (Sprint 3 T13)."""
import re

import numpy as np
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src.data.movie_filters import (
    available_years,
    filter_items,
    filter_movies,
    year_matches,
)
from src.data.onboarding import select_onboarding_movies
from tests.helpers import movie_card_text

# movie_id: (title, year, genres); movie 6 has no known year
MOVIES = {
    1: ("Alien Star", 1999, ["Action", "Sci-Fi"]),
    2: ("Funny Day", 2001, ["Comedy"]),
    3: ("Love Story", 1999, ["Drama", "Romance"]),
    4: ("Funny Fight", 1999, ["Action", "Comedy"]),
    5: ("Sad Story", 2001, ["Drama"]),
    6: ("Night Scream", None, ["Horror"]),
    7: ("Love Day", 2010, ["Comedy", "Romance"]),
}


def make_catalog():
    ids = list(MOVIES)
    return pd.DataFrame({
        "movie_id": ids,
        "title": [MOVIES[i][0] for i in ids],
        "year": pd.array([MOVIES[i][1] for i in ids], dtype="Int64"),   # like the parquet
        "genres": [np.array(MOVIES[i][2], dtype=object) for i in ids],
        "n_ratings": [100 - i for i in ids],
        "mean_rating": [4.0] * len(ids),
        "popularity_rank": ids,
        "imdb_id": [None] * len(ids),
        "imdb_url": [None] * len(ids),
        "tmdb_url": [None] * len(ids),
        "image_url": [None] * len(ids),
    })


def ids(movies):
    return list(movies["movie_id"])


# --- the filter rules -------------------------------------------------------------------------

def test_year_choices_are_known_years_newest_first():
    assert available_years(make_catalog()["year"]) == [2010, 2001, 1999]
    assert available_years([None, np.nan, pd.NA]) == []


def test_a_selected_year_keeps_only_movies_with_that_year():
    assert ids(filter_movies(make_catalog(), year=1999)) == [1, 3, 4]


def test_unknown_years_are_hidden_only_while_a_year_is_selected():
    assert year_matches(pd.NA, None)
    assert not year_matches(pd.NA, 1999)
    assert not year_matches(None, 1999)
    assert 6 in ids(filter_movies(make_catalog()))
    assert 6 not in ids(filter_movies(make_catalog(), year=2001))


def test_year_combines_with_title_and_genre_filters():
    catalog = make_catalog()
    assert ids(filter_movies(catalog, genres=["Comedy"], year=1999)) == [4]
    assert ids(filter_movies(catalog, query="story", year=1999)) == [3]
    assert ids(filter_movies(catalog, query="funny", genres=["Comedy", "Drama"], year=2001)) == [2]


def test_clearing_the_year_restores_what_the_other_filters_allow():
    catalog = make_catalog()
    with_year = filter_movies(catalog, genres=["Comedy"], year=2010)
    cleared = filter_movies(catalog, genres=["Comedy"], year=None)

    assert ids(with_year) == [7]
    pd.testing.assert_frame_equal(cleared, filter_movies(catalog, genres=["Comedy"]))
    assert ids(cleared) == [2, 4, 7]


def test_api_items_are_filtered_by_their_catalog_year():
    by_id = make_catalog().set_index("movie_id")
    items = [{"movie_id": m, "title": MOVIES[m][0]} for m in (7, 6, 3)]
    items.append({"movie_id": 99, "title": "Not In Catalog"})            # unknown year

    assert filter_items(items, by_id["genres"], year=1999, years_by_id=by_id["year"]) == [items[2]]
    assert filter_items(items, by_id["genres"], genres=["Romance"], year=2010,
                        years_by_id=by_id["year"]) == [items[0]]
    assert filter_items(items, by_id["genres"]) == items
    with pytest.raises(ValueError):
        filter_items(items, by_id["genres"], year=1999)


def test_onboarding_year_filter_does_not_change_which_movies_are_picked():
    catalog = make_catalog()
    picked = select_onboarding_movies(catalog, n=5)
    from_1999 = select_onboarding_movies(catalog, n=5, year=1999)

    assert ids(from_1999) == [m for m in ids(picked) if MOVIES[m][1] == 1999]


# --- the real pages, with a fake catalog --------------------------------------------------------

@pytest.fixture
def fake_catalog(tmp_path, monkeypatch):
    monkeypatch.setattr("src.storage.database.DB_PATH", tmp_path / "ui.db")
    monkeypatch.setattr("src.data.catalog.load_catalog", lambda *a, **k: make_catalog())
    # the pages cache the catalog with st.cache_data for the whole test process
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
    return [
        re.sub(r" \(\d{4}\)$", "", title)
        for title in movie_card_text(at, "movie-card-title")
    ]


def pick_year(at, key, *years):
    """Choose these years / decades in the year multi-select (an empty call clears it)."""
    at.multiselect(key=key).set_value([str(year) for year in years])
    return at.run()


def test_popular_movies_page_filters_by_year_with_genre_and_search(fake_catalog):
    at = page("popular_movies", movie_ratings={})
    assert at.multiselect(key="popular_year").options == ["2010s", "2000s", "1990s", "2010", "2001", "1999"]

    at = pick_year(at, "popular_year", 1999)
    assert shown_titles(at) == ["Alien Star", "Love Story", "Funny Fight"]

    at.multiselect(key="popular_genres").set_value(["Comedy"])
    at = at.run()
    assert shown_titles(at) == ["Funny Fight"]

    at = pick_year(at, "popular_year")        # clearing the year
    assert shown_titles(at) == ["Funny Day", "Funny Fight", "Love Day"]


def test_rated_by_you_offers_only_years_of_rated_movies(fake_catalog):
    at = page("logged_movies", movie_ratings={2: 4, 6: 3, 7: 5})
    assert at.multiselect(key="logged_year").options == ["2010s", "2000s", "2010", "2001"]

    at = pick_year(at, "logged_year", 2001)
    assert shown_titles(at) == ["Funny Day"]                 # "Night Scream" has no year


def test_recommended_filters_the_current_recommendations_by_year(fake_catalog):
    result = {
        "items": [{"movie_id": m, "title": MOVIES[m][0], "score": 1.0, "source": "knn"}
                  for m in (4, 7, 3, 6)],
        "fallback": False,
        "refreshed_at": "2026-12-18T10:00:00+00:00",
        "ratings": {1: 5},
    }
    at = page("recommended", movie_ratings={1: 5}, recommendations=result)
    assert at.multiselect(key="recommended_year").options == ["2010s", "1990s", "2010", "1999"]

    at = pick_year(at, "recommended_year", 1999)
    assert shown_titles(at) == ["Funny Fight", "Love Story"]


def test_changing_the_year_goes_back_to_page_one(fake_catalog):
    at = page("popular_movies", movie_ratings={})
    at.session_state.movie_page = 2
    at = pick_year(at, "popular_year", 2001)
    assert at.session_state.movie_page == 1


def test_a_selected_year_that_left_the_list_is_reset(fake_catalog):
    at = page("logged_movies", movie_ratings={7: 5, 2: 4})
    at = pick_year(at, "logged_year", 2010)
    assert shown_titles(at) == ["Love Day"]

    at.session_state.movie_ratings = {2: 4}                  # the 2010 movie is no longer rated
    at = at.run()

    assert not at.exception
    assert at.multiselect(key="logged_year").value == []
    assert shown_titles(at) == ["Funny Day"]


# --- decades ----------------------------------------------------------------------------------

def test_decade_choices_are_the_decades_with_movies_newest_first():
    from src.data.movie_filters import available_decades, decade_of

    assert available_decades(make_catalog()["year"]) == [2010, 2000, 1990]
    assert available_decades([None, np.nan, pd.NA]) == []
    assert decade_of(1994) == (1990, 1999)
    assert decade_of(2000) == (2000, 2009)


def test_a_selected_decade_keeps_every_movie_from_that_decade():
    from src.data.movie_filters import decade_of

    catalog = make_catalog()
    assert ids(filter_movies(catalog, year=decade_of(1999))) == [1, 3, 4]
    assert ids(filter_movies(catalog, year=decade_of(2005))) == [2, 5]          # 2001 is in the 2000s
    assert ids(filter_movies(catalog, year=(2000, 2019))) == [2, 5, 7]          # any range works
    assert year_matches(pd.NA, (1990, 1999)) is False                          # unknown year: hidden
    assert year_matches(1990, (1990, 1999)) and year_matches(1999, (1990, 1999))
    assert not year_matches(2000, (1990, 1999))


def test_a_decade_combines_with_the_other_filters():
    from src.data.movie_filters import decade_of

    assert ids(filter_movies(make_catalog(), genres=["Comedy"], year=decade_of(1999))) == [4]


def test_popular_movies_page_filters_by_decade(fake_catalog):
    at = page("popular_movies", movie_ratings={})

    at = pick_year(at, "popular_year", "1990s")
    assert sorted(shown_titles(at)) == ["Alien Star", "Funny Fight", "Love Story"]

    at = pick_year(at, "popular_year", "2000s")                    # 2001 movies only: 2010 is in the 2010s
    assert sorted(shown_titles(at)) == ["Funny Day", "Sad Story"]

    at = pick_year(at, "popular_year")
    assert len(shown_titles(at)) == len(MOVIES)                    # all of them again, also the one with no year


# --- several choices at once -------------------------------------------------------------------

def test_several_decades_and_years_match_any_of_them():
    from src.data.movie_filters import decade_of

    catalog = make_catalog()
    both = frozenset({decade_of(1999), decade_of(2010)})                       # the 1990s and the 2010s
    assert ids(filter_movies(catalog, year=both)) == [1, 3, 4, 7]
    mixed = frozenset({decade_of(1999), 2001})                                  # a decade and a single year
    assert ids(filter_movies(catalog, year=mixed)) == [1, 2, 3, 4, 5]
    assert year_matches(pd.NA, both) is False                                   # unknown year: hidden


def test_year_choices_can_be_searched_and_parsed():
    from app.year_filter import parse_choice, year_options

    assert year_options([2010, 2001, 1999]) == ["2010s", "2000s", "1990s", "2010", "2001", "1999"]
    assert parse_choice("1990s") == (1990, 1999)
    assert parse_choice("1999") == 1999


def test_popular_movies_page_accepts_several_year_choices(fake_catalog):
    at = page("popular_movies", movie_ratings={})

    at = pick_year(at, "popular_year", "1990s", "2000s")
    assert sorted(shown_titles(at)) == ["Alien Star", "Funny Day", "Funny Fight", "Love Story", "Sad Story"]

    at = pick_year(at, "popular_year", "1990s", "2010")                        # a decade plus one single year
    assert sorted(shown_titles(at)) == ["Alien Star", "Funny Fight", "Love Day", "Love Story"]
