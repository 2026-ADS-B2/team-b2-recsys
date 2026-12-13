"""Data for the "Rated by you" page (Sprint 3 T10)."""
import pandas as pd


def rated_movies(catalog: pd.DataFrame, ratings: dict) -> pd.DataFrame:
    """Join the viewer's {movie_id: rating} with the catalog.

    Adds a `your_rating` column. Highest-rated first, ties in popularity order.
    Ratings for movies that are not in the catalog are skipped.
    """
    if not ratings:
        return catalog.iloc[0:0].assign(your_rating=pd.Series(dtype="int64"))

    yours = pd.DataFrame(list(ratings.items()), columns=["movie_id", "your_rating"])
    joined = catalog.merge(yours, on="movie_id", how="inner")
    return joined.sort_values(
        ["your_rating", "popularity_rank"], ascending=[False, True]
    ).reset_index(drop=True)
