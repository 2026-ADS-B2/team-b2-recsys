"""Tests for the shared movie card (Sprint 3 T8)."""
import math

from streamlit.testing.v1 import AppTest

from app.movie_card import imdb_link, normalize_title, poster_url, rating_summary
from src.data.catalog import PLACEHOLDER_IMAGE
from tests.helpers import movie_card_text


def test_title_article_moves_to_front():
    assert normalize_title("Matrix, The", 1999) == "The Matrix (1999)"
    assert normalize_title("Few Good Men, A") == "A Few Good Men"


def test_title_with_alternative_name():
    assert normalize_title("City of Lost Children, The (Cité des enfants perdus, La)") == (
        "The City of Lost Children (Cité des enfants perdus, La)"
    )


def test_title_without_article_is_unchanged():
    assert normalize_title("Toy Story", 1995) == "Toy Story (1995)"


def test_missing_title_and_year():
    assert normalize_title(None, None) == "Untitled movie"
    assert normalize_title(float("nan"), math.nan) == "Untitled movie"


def test_rating_summary():
    assert rating_summary(4.134, 329) == "★ 4.1 (329 ratings)"
    assert rating_summary(3.0, 1) == "★ 3.0 (1 rating)"


def test_rating_summary_without_ratings():
    assert rating_summary(None, 0) == "No ratings yet"
    assert rating_summary(float("nan"), None) == "No ratings yet"


def test_poster_falls_back_to_placeholder():
    assert poster_url(None) == PLACEHOLDER_IMAGE
    assert poster_url("") == PLACEHOLDER_IMAGE
    assert poster_url("https://img/x.jpg") == "https://img/x.jpg"


def test_imdb_link_only_when_present():
    assert imdb_link(None) is None
    assert imdb_link(float("nan")) is None
    assert imdb_link("https://www.imdb.com/title/tt0133093/") == "https://www.imdb.com/title/tt0133093/"


CARD_SCRIPT = """
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

from app.movie_card import render_movie_card
render_movie_card({MOVIE})
"""


def run_card(movie: dict) -> AppTest:
    at = AppTest.from_string(CARD_SCRIPT.replace("{MOVIE}", repr(movie)))
    return at.run()


def test_card_renders_with_all_fields_missing():
    at = run_card({})
    assert not at.exception
    assert movie_card_text(at, "movie-card-title") == ["Untitled movie"]
    assert movie_card_text(at, "frame-rating") == ["No ratings yet"]


def test_card_renders_full_movie():
    at = run_card({
        "movie_id": 2571, "title": "Matrix, The", "year": 1999,
        "mean_rating": 4.19, "n_ratings": 278,
        "imdb_url": "https://www.imdb.com/title/tt0133093/", "image_url": None,
    })
    assert not at.exception
    assert movie_card_text(at, "movie-card-title") == ["The Matrix (1999)"]
    assert "278 ratings" in movie_card_text(at, "frame-rating")[0]


def test_card_escapes_title_markup():
    at = run_card({"title": "<script>alert(1)</script>"})

    assert not at.exception
    title_element = next(m.value for m in at.markdown if "movie-card-title" in m.value)
    assert "<script>" not in title_element
    assert "&lt;script&gt;" in title_element


def test_recommendation_uses_catalog_fields_and_match_score():
    import pandas as pd

    from app.movie_card import recommendation_card_data

    catalog_by_id = pd.DataFrame({
        "movie_id": [2571], "title": ["Matrix, The"], "year": [1999],
        "mean_rating": [4.19], "n_ratings": [278],
        "imdb_url": ["https://www.imdb.com/title/tt0133093/"],
    }).set_index("movie_id")

    movie, note = recommendation_card_data({"movie_id": 2571, "title": "Matrix, The", "score": 0.873}, catalog_by_id)
    assert movie["n_ratings"] == 278 and movie["movie_id"] == 2571
    assert note == "Best match"
    _, note = recommendation_card_data({"movie_id": 2571, "title": "Matrix, The", "score": 0.5}, catalog_by_id, top_score=0.873)
    assert note == "Worth a look"

    movie, note = recommendation_card_data({"movie_id": 1, "title": "Toy Story", "source": "popular"}, catalog_by_id)
    assert movie == {"movie_id": 1, "title": "Toy Story"}
    assert note == "Popular pick"
