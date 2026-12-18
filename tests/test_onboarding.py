import pandas as pd

from src.data.onboarding import select_onboarding_movies


def make_catalog():
    # popularity_rank 1 = most popular. Action/Drama dominate the top,
    # like in the real MovieLens catalog.
    rows = [
        (1, ["Action", "Drama"], 1),
        (2, ["Action"], 2),
        (3, ["Drama"], 3),
        (4, ["Action"], 4),
        (5, ["Romance"], 5),
        (6, ["Comedy", "Romance"], 6),
        (7, ["Documentary"], 7),
        (8, [], 8),  # no genres -> never picked by round-robin
    ]
    return pd.DataFrame(rows, columns=["movie_id", "genres", "popularity_rank"])


def test_one_per_genre_in_first_round():
    # Genres alphabetical: Action, Comedy, Documentary, Drama, Romance
    # Round 1: Action->1, Comedy->6, Documentary->7, Drama->3 (1 is taken), Romance->5
    out = select_onboarding_movies(make_catalog(), n=5)
    assert set(out["movie_id"]) == {1, 6, 7, 3, 5}


def test_no_duplicates_and_stops_at_n():
    out = select_onboarding_movies(make_catalog(), n=6)
    assert len(out) == 6
    assert out["movie_id"].is_unique


def test_small_catalog_does_not_loop_forever():
    # Only 7 movies have genres, so asking for 30 gives 7
    out = select_onboarding_movies(make_catalog(), n=30)
    assert len(out) == 7


def test_output_in_popularity_order():
    out = select_onboarding_movies(make_catalog(), n=5)
    assert list(out["popularity_rank"]) == sorted(out["popularity_rank"])


def test_reproducible():
    a = select_onboarding_movies(make_catalog(), n=5)
    b = select_onboarding_movies(make_catalog(), n=5)
    pd.testing.assert_frame_equal(a, b)


def test_title_search_filters_only_selected_onboarding_movies():
    catalog = make_catalog()
    catalog["title"] = [f"Film {movie_id}" for movie_id in catalog["movie_id"]]

    matches_choice = select_onboarding_movies(catalog, n=5, query="fIlM 1")
    outside_choices = select_onboarding_movies(catalog, n=5, query="film 2")

    assert list(matches_choice["movie_id"]) == [1]
    assert outside_choices.empty