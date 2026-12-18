"""Shared filters for every movie list (Sprint 3 T12, title search from T11).

The same rules apply on Popular movies, Recommended, Rated by you and onboarding.
Filters run in this order; each one only removes movies, never adds or reorders them:

1. title search (`title_matches`): literal, case-insensitive substring
2. genre: with several genres selected, a movie is kept if it has ANY of them (OR)

With no search text and no genres selected the list is unchanged.
"""
from collections.abc import Iterable

import pandas as pd

from src.data.title_search import title_matches


def movie_genres(genres) -> list[str]:
    """A movie's genres as a plain list (the catalog stores arrays; missing -> [])."""
    if genres is None or (isinstance(genres, float) and pd.isna(genres)):
        return []
    if isinstance(genres, str):
        return [genres]
    return list(genres)


def available_genres(genre_lists: Iterable) -> list[str]:
    """The genres that occur in this list of movies, sorted, for the genre choices."""
    return sorted({genre for genres in genre_lists for genre in movie_genres(genres)})


def genre_matches(genres, selected: Iterable[str]) -> bool:
    """True if nothing is selected or the movie has at least one selected genre."""
    selected = set(selected)
    return not selected or bool(selected & set(movie_genres(genres)))


def filter_movies(movies: pd.DataFrame, query: str = "", genres: Iterable[str] = ()) -> pd.DataFrame:
    """Apply title search, then the genre filter, to a DataFrame with title and genres columns."""
    genres = list(genres)
    if query:
        movies = movies[movies["title"].map(lambda title: title_matches(title, query)).astype(bool)]
    if genres:
        movies = movies[movies["genres"].map(lambda g: genre_matches(g, genres)).astype(bool)]
    return movies


def filter_items(items: list[dict], genres_by_id, query: str = "", genres: Iterable[str] = ()) -> list[dict]:
    """The same filters for a list of API items ({movie_id, title, ...}).

    `genres_by_id` maps movie_id -> genres (e.g. the catalog's genres column indexed by
    movie_id); a movie that is not in it has no genres, so it is hidden while a genre is selected.
    """
    genres = list(genres)
    return [
        item for item in items
        if title_matches(item.get("title"), query)
        and (not genres or genre_matches(genres_by_id.get(item["movie_id"]), genres))
    ]
