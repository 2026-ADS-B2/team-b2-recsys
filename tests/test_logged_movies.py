"""Tests for the "Rated by you" page (Sprint 3 T10)."""
import pandas as pd
from streamlit.testing.v1 import AppTest

from app.logged_movies import rated_movies


def make_catalog():
    return pd.DataFrame({
        "movie_id": [1, 2, 3, 4],
        "title": ["Toy Story", "Matrix, The", "Heat", "Jumanji"],
        "popularity_rank": [1, 2, 3, 4],
    })


def test_only_rated_movies_with_your_rating():
    out = rated_movies(make_catalog(), {2: 5, 4: 3})
    assert set(out["movie_id"]) == {2, 4}
    assert dict(zip(out["movie_id"], out["your_rating"])) == {2: 5, 4: 3}


def test_latest_rated_first():
    # dict order = rating order (oldest first): 3, then 1, then 4
    out = rated_movies(make_catalog(), {3: 2, 1: 5, 4: 5})
    assert list(out["movie_id"]) == [4, 1, 3]


def test_rerated_movie_moves_to_top():
    from app.ratings_state import record_rating

    session = {"movie_ratings": {}}
    for movie_id, stars in [(1, 4), (2, 3), (3, 5), (1, 2)]:  # movie 1 is rated again last
        record_rating(movie_id, stars, viewer={"type": "guest"}, session=session)
    out = rated_movies(make_catalog(), session["movie_ratings"])
    assert list(out["movie_id"]) == [1, 3, 2]
    assert out.loc[0, "your_rating"] == 2


def test_unknown_movie_is_skipped():
    out = rated_movies(make_catalog(), {2: 4, 999: 5})
    assert list(out["movie_id"]) == [2]


def test_no_ratings_gives_empty_table():
    out = rated_movies(make_catalog(), {})
    assert out.empty
    assert "your_rating" in out.columns


PAGE_SCRIPT = """
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

import pandas as pd
import streamlit as st
from app.logged_movies import rated_movies
from app.movie_card import render_movie_grid

catalog = pd.DataFrame({"movie_id": [1, 2], "title": ["Toy Story", "Matrix, The"],
                        "popularity_rank": [1, 2]})
movies = rated_movies(catalog, st.session_state.get("movie_ratings", {}))
if movies.empty:
    st.info("You haven't rated any movies yet.")
else:
    render_movie_grid(movies, key_prefix="logged_")
"""


def test_empty_state_message():
    at = AppTest.from_string(PAGE_SCRIPT).run()
    assert not at.exception
    assert "haven't rated" in at.info[0].value


def test_rated_movie_shows_as_card():
    at = AppTest.from_string(PAGE_SCRIPT)
    at.session_state["movie_ratings"] = {2: 4}
    at.run()
    assert not at.exception
    assert any("The Matrix" in m.value for m in at.markdown)
    assert not any("Toy Story" in m.value for m in at.markdown)
