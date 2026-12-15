"""Data for the "Rated by you" page (Sprint 3 T10)."""
import pandas as pd


def rated_movies(catalog: pd.DataFrame, ratings: dict) -> pd.DataFrame:
    """Join the viewer's {movie_id: rating} with the catalog, latest rated first.

    `ratings` is in the order the movies were (last) rated, oldest first
    (see get_ratings / record_rating), so we simply reverse that order.
    Adds a `your_rating` column. Ratings for movies not in the catalog are skipped.
    """
    if not ratings:
        return catalog.iloc[0:0].assign(your_rating=pd.Series(dtype="int64"))

    yours = pd.DataFrame(
        [(movie_id, rating, order) for order, (movie_id, rating) in enumerate(ratings.items())],
        columns=["movie_id", "your_rating", "rated_order"],
    )
    joined = catalog.merge(yours, on="movie_id", how="inner")
    joined = joined.sort_values("rated_order", ascending=False)
    return joined.drop(columns="rated_order").reset_index(drop=True)
