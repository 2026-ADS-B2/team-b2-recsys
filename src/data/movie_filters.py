"""Shared filters for every movie list (Sprint 3 T11 title, T12 genre, T13 year).

The same rules apply on Popular movies, Recommended, Rated by you and onboarding.
Filters run in this order; each one only removes movies, never adds or reorders them,
so the result is the same whatever the order (it is fixed here to keep it simple):

1. title search (`title_matches`): literal, case-insensitive substring
2. genre: with several genres selected, a movie is kept if it has ANY of them (OR)
3. year: one year; only movies with exactly that year are kept. Movies with an unknown
   year are hidden while a year is selected. The year is the catalog's `year` field
   (from the MovieLens title), not an exact release date.

With no search text, no genres and no year selected the list is unchanged; clearing a
filter brings back everything the other filters still allow.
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


def movie_year(year) -> int | None:
    """A movie's year as an int, or None if it is unknown."""
    if year is None or pd.isna(year):
        return None
    return int(year)


def available_years(years: Iterable) -> list[int]:
    """The known years in this list of movies, newest first, for the year choices."""
    return sorted({y for y in map(movie_year, years) if y is not None}, reverse=True)


def decade_of(year: int) -> tuple[int, int]:
    """The first and last year of the decade a year belongs to: 1994 -> (1990, 1999)."""
    start = int(year) // 10 * 10
    return (start, start + 9)


def available_decades(years: Iterable) -> list[int]:
    """The first year of every decade that has a known year in this list, newest first (2010, 2000, 1990...)."""
    return sorted({decade_of(y)[0] for y in map(movie_year, years) if y is not None}, reverse=True)


def year_matches(year, selected) -> bool:
    """True if no year is selected, or the movie's (known) year fits the selection.

    `selected` is None (no filter), one year (int), one decade as (first_year, last_year), or a set of
    those (several choices at once: the movie matches if it fits any of them). A movie with an unknown
    year never matches a selection."""
    if selected is None:
        return True
    known = movie_year(year)
    if isinstance(selected, (set, frozenset, list)):
        return known is not None and any(year_matches(known, choice) for choice in selected)
    if isinstance(selected, tuple):
        return known is not None and int(selected[0]) <= known <= int(selected[1])
    return known == int(selected)


def genre_matches(genres, selected: Iterable[str]) -> bool:
    """True if nothing is selected or the movie has at least one selected genre."""
    selected = set(selected)
    return not selected or bool(selected & set(movie_genres(genres)))


def filter_movies(
    movies: pd.DataFrame, query: str = "", genres: Iterable[str] = (), year: int | None = None
) -> pd.DataFrame:
    """Apply title search, genre and year filters (in that order) to a DataFrame
    with title, genres and year columns. A column is only read when its filter is active."""
    genres = list(genres)
    if query:
        movies = movies[movies["title"].map(lambda title: title_matches(title, query)).astype(bool)]
    if genres:
        movies = movies[movies["genres"].map(lambda g: genre_matches(g, genres)).astype(bool)]
    if year is not None:
        movies = movies[movies["year"].map(lambda y: year_matches(y, year)).astype(bool)]
    return movies


def filter_items(
    items: list[dict],
    genres_by_id,
    query: str = "",
    genres: Iterable[str] = (),
    year: int | None = None,
    years_by_id=None,
) -> list[dict]:
    """The same filters for a list of API items ({movie_id, title, ...}).

    `genres_by_id` and `years_by_id` map movie_id -> genres / year (e.g. the catalog's columns
    indexed by movie_id). A movie that is not in them has no genres and an unknown year, so it
    is hidden while a genre or a year is selected.
    """
    genres = list(genres)
    if year is not None and years_by_id is None:
        raise ValueError("years_by_id is needed to filter by year")
    return [
        item for item in items
        if title_matches(item.get("title"), query)
        and (not genres or genre_matches(genres_by_id.get(item["movie_id"]), genres))
        and (year is None or year_matches(years_by_id.get(item["movie_id"]), year))
    ]


# --- sorting for the Popular movies page (S3 T17) ----------------------------------------------

MOST_POPULAR = "Most popular"
HIGHEST_RATED = "Highest rated"
NEWEST = "Newest"
OLDEST = "Oldest"
TITLE_AZ = "Title A-Z"
SORT_CHOICES = [MOST_POPULAR, HIGHEST_RATED, NEWEST, OLDEST, TITLE_AZ]
MIN_RATINGS_TO_RANK = 10   # fewer ratings: the average is too noisy to put a movie first


def sort_movies(movies: pd.DataFrame, sort_by: str = MOST_POPULAR) -> pd.DataFrame:
    """Order a list of movies. "Most popular" keeps the catalog order (popularity_rank).

    Movies with an unknown year go last for Newest / Oldest; movies with fewer than
    MIN_RATINGS_TO_RANK ratings go after the others for Highest rated. Ties are broken by
    popularity_rank, so the order is always the same.
    """
    if sort_by not in SORT_CHOICES:
        raise ValueError(f"unknown sort: {sort_by!r}")
    if movies.empty or sort_by == MOST_POPULAR:
        return movies.sort_values("popularity_rank") if "popularity_rank" in movies else movies
    if sort_by == HIGHEST_RATED:
        enough = (movies["n_ratings"].fillna(0) >= MIN_RATINGS_TO_RANK).astype(int)
        return movies.assign(_enough=enough).sort_values(
            ["_enough", "mean_rating", "n_ratings", "popularity_rank"],
            ascending=[False, False, False, True], na_position="last",
        ).drop(columns="_enough")
    if sort_by in (NEWEST, OLDEST):
        return movies.sort_values(
            ["year", "popularity_rank"], ascending=[sort_by == OLDEST, True], na_position="last"
        )
    return movies.assign(_key=movies["title"].str.casefold()).sort_values(
        ["_key", "popularity_rank"]
    ).drop(columns="_key")
