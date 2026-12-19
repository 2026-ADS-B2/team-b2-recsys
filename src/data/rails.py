"""Which movies go into the horizontal "rails" of the Recommended page (Sprint 3 T17).

Pure functions, no Streamlit, so the choice of rails can be tested on its own.
"""
from collections import Counter

from src.data.movie_filters import movie_genres

IGNORED_GENRES = {"(no genres listed)", "IMAX"}


def genre_rails(
    items: list[dict],
    genres_by_id,
    n_rails: int = 2,
    per_rail: int = 10,
    min_items: int = 4,
    skip_ids=(),
) -> list[tuple[str, list[dict]]]:
    """Up to `n_rails` (genre, items) pairs for the genres that appear most in `items`.

    `items` are API recommendations in ranking order and `genres_by_id` maps movie_id -> genres.
    Inside a rail the ranking order is kept. A movie is shown in one rail only, and never if its id
    is in `skip_ids` (e.g. the movie already shown as the featured one). A genre needs at least
    `min_items` movies to get a rail.
    """
    skip = set(skip_ids)
    pool = [item for item in items if item["movie_id"] not in skip]
    counts = Counter(
        genre
        for item in pool
        for genre in movie_genres(genres_by_id.get(item["movie_id"]))
        if genre not in IGNORED_GENRES
    )
    rails, used = [], set()
    for genre, _ in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])):
        chosen = [
            item for item in pool
            if item["movie_id"] not in used
            and genre in movie_genres(genres_by_id.get(item["movie_id"]))
        ][:per_rail]
        if len(chosen) < min_items:
            continue
        rails.append((genre, chosen))
        used.update(item["movie_id"] for item in chosen)
        if len(rails) == n_rails:
            break
    return rails
