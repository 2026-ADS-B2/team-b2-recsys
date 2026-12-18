"""S3 T9: pick a genre-balanced set of onboarding movies.

New users rate these movies first, so the kNN model gets a signal
from every genre instead of only the most popular ones (Action, Drama).
"""
import pandas as pd

from src.data.catalog import load_catalog
from src.data.movie_filters import filter_movies


def select_onboarding_movies(
    catalog: pd.DataFrame, n: int = 30, query: str = "", genres=(), year=None
) -> pd.DataFrame:
    """Return up to n distinct movies, picked round-robin across genres.

    1. Genres are sorted alphabetically.
    2. Inside each genre, movies are ordered by popularity_rank (1 = most popular).
    3. Each round takes the most popular not-yet-selected movie from every genre.
    4. Stop at n movies, or when no genre has movies left.
    5. The result is returned in overall popularity order.

    `query`, `genres` and `year` (S3 T11-T13) only filter this fixed selection: they never change
    which movies are picked. See src/data/movie_filters.py for the filter rules.
    """
    # Step 1 + 2: for every genre, a list of movie_ids from most to least popular
    by_popularity = catalog.sort_values("popularity_rank")
    genre_to_ids = {}
    for movie_id, movie_genre_list in zip(by_popularity["movie_id"], by_popularity["genres"]):
        for genre in list(movie_genre_list):
            genre_to_ids.setdefault(genre, []).append(movie_id)
    genres_sorted = sorted(genre_to_ids)

    selected = []        # movie_ids in the order we picked them
    selected_set = set() # same ids, for a fast "already picked?" check

    # Step 3 + 4: round-robin, one movie per genre per round
    position = {genre: 0 for genre in genres_sorted}  # where we stopped in each genre
    while len(selected) < n:
        added_this_round = False
        for genre in genres_sorted:
            ids = genre_to_ids[genre]
            # skip movies already picked through another genre
            while position[genre] < len(ids) and ids[position[genre]] in selected_set:
                position[genre] += 1
            if position[genre] < len(ids):
                movie_id = ids[position[genre]]
                selected.append(movie_id)
                selected_set.add(movie_id)
                position[genre] += 1
                added_this_round = True
                if len(selected) == n:
                    break
        if not added_this_round:  # every genre is exhausted
            break

    # Step 5: show the picked movies in overall popularity order
    result = catalog[catalog["movie_id"].isin(selected)]
    result = result.sort_values("popularity_rank").reset_index(drop=True)

    result = filter_movies(result, query, genres, year)

    return result.reset_index(drop=True)


MIN_RATINGS = 5  # S3 T14: ratings needed before Continue

# S3 T14: sort choices on the onboarding screen -> (columns, ascending)
SORT_OPTIONS = {
    "Most popular": (["popularity_rank", "movie_id"], [True, True]),
    "Highest average rating": (["mean_rating", "n_ratings", "movie_id"], [False, False, True]),
}


def sort_onboarding_movies(movies: pd.DataFrame, sort_by: str = "Most popular") -> pd.DataFrame:
    """Order the onboarding movies by popularity (default) or by highest average rating.

    Ties are broken by number of ratings and movie_id, so the order is always the same.
    """
    columns, ascending = SORT_OPTIONS[sort_by]
    return movies.sort_values(columns, ascending=ascending, kind="stable").reset_index(drop=True)


def onboarding_progress(ratings: dict, minimum: int = MIN_RATINGS) -> tuple[int, bool]:
    """(number of distinct rated movies, True if the viewer may continue)."""
    count = len({int(movie_id) for movie_id in ratings})
    return count, count >= minimum


def load_onboarding_movies(n: int = 30, query: str = "", genres=(), year=None) -> pd.DataFrame:
    """Convenience wrapper used by the app: read the catalog and pick n movies."""
    return select_onboarding_movies(load_catalog(), n=n, query=query, genres=genres, year=year)
