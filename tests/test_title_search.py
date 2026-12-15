from src.data.title_search import title_matches


def test_title_search_is_partial_case_insensitive_and_literal():
    assert title_matches("The Matrix Reloaded", "matrix")
    assert title_matches("The Matrix Reloaded", "TRI")
    assert title_matches("The Matrix Reloaded", "")
    assert not title_matches("The Matrix Reloaded", "mat.*")
    assert not title_matches(None, "matrix")