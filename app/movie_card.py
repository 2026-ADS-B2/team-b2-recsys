"""One shared movie card for every page of the movie app (Sprint 3 T8).

A card shows: poster (or a placeholder), the normalized title, the average
rating and how many people rated it, 5 editable stars, and an IMDb link when
the movie has one. Every field may be missing; the card still renders.
"""
import re

import pandas as pd
import streamlit as st

from app.ratings_state import record_rating
from src.data.catalog import PLACEHOLDER_IMAGE

# MovieLens writes "Matrix, The" -> we show "The Matrix"
ARTICLES = ("The", "A", "An", "Les", "La", "Le", "Il", "Das", "Der", "Die", "El", "Los", "Las")
TRAILING_ARTICLE = re.compile(r"^(?P<name>.+), (?P<article>" + "|".join(ARTICLES) + r")(?P<rest> \(.*\))?$")


def is_missing(value) -> bool:
    """True for None, NaN, pd.NA and empty strings."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):  # lists / arrays are not "missing"
        return False


def normalize_title(title, year=None) -> str:
    """'Matrix, The' + 1999 -> 'The Matrix (1999)'. Missing title -> 'Untitled movie'."""
    if is_missing(title):
        return "Untitled movie"
    title = str(title).strip()
    match = TRAILING_ARTICLE.match(title)
    if match:
        title = f"{match['article']} {match['name']}{match['rest'] or ''}"
    if not is_missing(year):
        title = f"{title} ({int(year)})"
    return title


def rating_summary(mean_rating, n_ratings) -> str:
    """'★ 4.13 / 5 · 329 ratings', or 'No ratings yet' when there is nothing to show."""
    if is_missing(n_ratings) or int(n_ratings) <= 0 or is_missing(mean_rating):
        return "No ratings yet"
    n = int(n_ratings)
    return f"★ {float(mean_rating):.2f} / 5 · {n:,} rating{'' if n == 1 else 's'}"


def poster_url(url) -> str:
    """The poster URL, or the shared placeholder when it is missing."""
    return PLACEHOLDER_IMAGE if is_missing(url) else str(url)


def imdb_link(url):
    """The IMDb URL, or None when the movie has no IMDb id."""
    return None if is_missing(url) else str(url)


def render_movie_card(movie, known_movie_ids=None, key_prefix: str = "", note: str | None = None) -> None:
    """Draw one movie card. `movie` is a catalog row (pandas Series) or a dict.

    `note` is an optional extra line, e.g. the match score on the Recommended page.
    """
    movie = dict(movie)
    movie_id = movie.get("movie_id")

    with st.container(border=True):
        st.image(poster_url(movie.get("image_url")), width="stretch")
        st.markdown(f"**{normalize_title(movie.get('title'), movie.get('year'))}**")
        st.caption(rating_summary(movie.get("mean_rating"), movie.get("n_ratings")))
        if note:
            st.caption(note)

        if not is_missing(movie_id):
            movie_id = int(movie_id)
            ratings = st.session_state.setdefault("movie_ratings", {})
            rating_key = f"{key_prefix}rating_{movie_id}"

            # show the viewer's saved rating (st.feedback counts stars from 0)
            if movie_id in ratings and rating_key not in st.session_state:
                st.session_state[rating_key] = ratings[movie_id] - 1

            stars = st.feedback("stars", key=rating_key)
            if stars is not None:
                record_rating(movie_id, stars + 1, known_movie_ids)

        link = imdb_link(movie.get("imdb_url"))
        if link:
            st.link_button("View on IMDb", link)


def render_movie_grid(movies, known_movie_ids=None, key_prefix: str = "", per_row: int = 5, notes=None) -> None:
    """Draw movies (a DataFrame or a list of dicts) as rows of shared cards.

    `notes` is an optional list with one extra line per movie (or None).
    """
    if isinstance(movies, pd.DataFrame):
        movies = [row for _, row in movies.iterrows()]
    notes = notes if notes is not None else [None] * len(movies)
    for row_start in range(0, len(movies), per_row):
        columns = st.columns(per_row)
        row = zip(movies[row_start : row_start + per_row], notes[row_start : row_start + per_row])
        for column, (movie, note) in zip(columns, row):
            with column:
                render_movie_card(movie, known_movie_ids, key_prefix, note)


def recommendation_card_data(item: dict, catalog_by_id: pd.DataFrame) -> tuple[dict, str | None]:
    """Turn one API recommendation into (card fields, note) for the shared card.

    Card fields come from the catalog when the movie is there (poster, ratings,
    IMDb link); otherwise only what the API sent. The note is the match score
    or "Popular pick".
    """
    movie = {"movie_id": item.get("movie_id"), "title": item.get("title")}
    movie_id = item.get("movie_id")
    if movie_id in catalog_by_id.index:
        movie = {**catalog_by_id.loc[movie_id].to_dict(), "movie_id": movie_id}

    if item.get("source") == "popular":
        note = "Popular pick"
    elif item.get("score") is not None:
        note = f"Match score: {item['score']:.2f}"
    else:
        note = None
    return movie, note
