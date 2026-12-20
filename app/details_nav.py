"""Moving between movies inside the details window (previous / next arrows).

Pure functions and one small class, no Streamlit, so they can be tested directly.

A `DetailsNav` describes the list a movie was opened from: the ids in display order, where the
cards on screen start in that list (`offset`), and what happens past the ends:
* `wrap=True`  for short lists (a carousel row, the banner): after the last movie comes the first;
* `wrap=False` for long lists (Popular, All recommendations, Rated by you, onboarding): the arrows
  stop at the last movie, and the window can carry on into the next page of the list.
`page_key` / `page_size` say which page counter (in st.session_state) the list is paged with, so the
page behind the window follows the movie that is shown.
"""
from dataclasses import dataclass


@dataclass
class DetailsNav:
    ids: list
    offset: int = 0
    wrap: bool = False
    page_key: str | None = None
    page_size: int | None = None

    def at(self, position: int) -> dict:
        """The state stored when the card at `position` (among the cards drawn) is opened."""
        return {
            "ids": self.ids,
            "index": self.offset + position,
            "wrap": self.wrap,
            "page_key": self.page_key,
            "page_size": self.page_size,
        }


def step_index(index: int, delta: int, total: int, wrap: bool) -> int:
    """The index after moving `delta` steps. With `wrap` it goes round; without it stops at the ends."""
    if total <= 0:
        return 0
    if wrap:
        return (index + delta) % total
    return min(max(index + delta, 0), total - 1)


def can_step(index: int, delta: int, total: int, wrap: bool) -> bool:
    """Whether an arrow does anything: a list of one never moves; without `wrap` the ends are dead ends."""
    if total <= 1:
        return False
    return wrap or 0 <= index + delta < total


def page_for_index(index: int, page_size: int | None) -> int | None:
    """The 1-based page of a list that contains this index (None when the list is not paged)."""
    if not page_size:
        return None
    return index // page_size + 1


def position_text(index: int, total: int) -> str:
    return f"{index + 1:,} of {total:,}"
