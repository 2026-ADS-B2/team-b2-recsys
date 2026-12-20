"""Tests for the previous / next arrows of the details window (list logic only)."""
from app.details_nav import DetailsNav, can_step, page_for_index, position_text, step_index


def test_short_list_goes_round():
    assert step_index(4, 1, 5, wrap=True) == 0
    assert step_index(0, -1, 5, wrap=True) == 4


def test_long_list_stops_at_both_ends():
    assert step_index(4, 1, 5, wrap=False) == 4
    assert step_index(0, -1, 5, wrap=False) == 0
    assert step_index(2, 1, 5, wrap=False) == 3


def test_arrows_that_do_nothing_are_disabled():
    assert can_step(4, 1, 5, wrap=True) and can_step(0, -1, 5, wrap=True)
    assert not can_step(4, 1, 5, wrap=False) and not can_step(0, -1, 5, wrap=False)
    assert can_step(0, 1, 5, wrap=False) and can_step(4, -1, 5, wrap=False)
    assert not can_step(0, 1, 1, wrap=True)       # a list of one movie has nowhere to go


def test_window_carries_on_into_the_next_page():
    # page 2 of 15-per-page starts at index 15; the last card of page 1 is index 14
    assert page_for_index(14, 15) == 1
    assert page_for_index(15, 15) == 2
    assert page_for_index(30, 15) == 3
    assert page_for_index(3, None) is None


def test_position_text():
    assert position_text(0, 10) == "1 of 10"
    assert position_text(1233, 2500) == "1,234 of 2,500"


def test_card_position_is_counted_from_the_start_of_the_page():
    nav = DetailsNav(list(range(100, 140)), offset=15, wrap=False, page_key="movie_page", page_size=15)
    state = nav.at(2)
    assert state["index"] == 17 and state["ids"][17] == 117
    assert state["page_key"] == "movie_page" and state["wrap"] is False
