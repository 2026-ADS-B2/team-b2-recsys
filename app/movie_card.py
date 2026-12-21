"""One shared movie card for every page of the movie app (Sprint 3 T8, restyled in T17).

A card shows: poster (or a placeholder) with an info panel on hover / keyboard focus, the normalized
title, the average rating and how many people rated it, 5 editable stars and an IMDb link when the
movie has one. Clicking the poster opens the details window with synopsis and trailer
(`app/movie_details.py`). Every field may be missing; the card still renders.

The text/HTML pieces live in `app/card_html.py` (no Streamlit, tested directly); the look is in
`app/styles.py`. The public helpers `normalize_title`, `rating_summary`, `poster_url` and
`imdb_link` are still importable from here.
"""
from html import escape

import pandas as pd
import streamlit as st

from app.card_html import (  # noqa: F401  (re-exported: other modules and tests import them here)
    ARTICLES,
    TRAILING_ARTICLE,
    hero_carousel_html,
    hero_script_js,
    imdb_link,
    is_missing,
    match_label,
    normalize_title,
    note_html,
    poster_html,
    poster_url,
    rail_title_html,
    rating_html,
    rating_summary,
    short_rating,
    title_html,
)
from app.details_nav import DetailsNav
from app.movie_details import open_movie_details
from app.ratings_state import apply_star_change, show_saved_stars
from app.scroll import SCROLL_TO_LIST_KEY, scroll_to_element

RATING_ERROR_KEY = "_card_rating_error"
RATING_ERROR = "Your rating could not be saved. Please try again."


def _card_stars_changed(movie_id: int, known_movie_ids, widget_key: str) -> None:
    """The viewer clicked the card's stars (or the selected star again, to remove the rating)."""
    if not apply_star_change(movie_id, st.session_state.get(widget_key), known_movie_ids):
        st.session_state[RATING_ERROR_KEY] = True


def _card_id(movie_id) -> str:
    return "x" if is_missing(movie_id) else str(int(movie_id))


def render_movie_card(
    movie,
    known_movie_ids=None,
    key_prefix: str = "",
    note: str | None = None,
    compact: bool = False,
    reserve_note: bool = False,
    nav: dict | None = None,
) -> None:
    """Draw one movie card. `movie` is a catalog row (pandas Series) or a dict.

    `note` is an optional extra line, e.g. the match score on the Recommended page.
    `compact` draws the small version used in the horizontal rails: poster and title only;
    the viewer rates it in the details window. `key_prefix` must differ for every place where
    the same movie can be drawn on one page. `nav` (from `DetailsNav.at`) tells the details window
    which list this card belongs to, for its Previous / Next buttons.
    """
    movie = dict(movie)
    movie_id = movie.get("movie_id")
    has_id = not is_missing(movie_id)
    card_id = _card_id(movie_id)
    rating_key = f"{key_prefix}rating_{card_id}"
    title = normalize_title(movie.get("title"), movie.get("year"))
    open_clicked = False

    with st.container(key=f"mcard_{key_prefix}{card_id}"):
        st.markdown(poster_html(movie), unsafe_allow_html=True)
        if has_id:
            # a real (invisible) button laid over the poster: works with keyboard and screen readers
            open_clicked = st.button(f"Open details: {title}", key=f"mopen_{key_prefix}{card_id}")

        if compact:
            st.markdown(
                f'<div class="rail-card-title">{escape(title)}</div>'
                f'<p class="rail-card-rating">{escape(short_rating(movie.get("mean_rating"), movie.get("n_ratings")))}</p>'
                f'<div class="mc-noteslot">{note_html(note)}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(title_html(movie), unsafe_allow_html=True)
            st.markdown(rating_html(movie), unsafe_allow_html=True)
            if note or reserve_note:      # same height with or without a tag: rows stay aligned
                st.markdown(f'<div class="mc-noteslot">{note_html(note)}</div>', unsafe_allow_html=True)

            if has_id:
                movie_id = int(movie_id)
                # The stars keep one fixed key and always show the saved rating (see show_saved_stars);
                # only a click on them changes it. Their returned value is never used: after the details
                # window changed a rating an old value could come back and overwrite the new rating.
                show_saved_stars(rating_key, movie_id)
                st.feedback(
                    "stars", key=rating_key,
                    on_change=_card_stars_changed, args=(movie_id, known_movie_ids, rating_key),
                )

            link = imdb_link(movie.get("imdb_url"))
            if link:
                st.link_button("View on IMDb", link)

    if open_clicked:
        open_movie_details(movie, known_movie_ids, nav=nav)


def render_hero_carousel(slides, known_movie_ids=None) -> None:
    """The banner at the top of Recommended: the viewer's top picks, one after another (a carousel).

    `slides` is a list of (movie, note). The banner changes on its own every few seconds and
    pauses while the pointer is over it; the arrows and the numbers under it skip ahead (or back)
    at once (the script is in `hero_script_js`). Each slide has its own "Synopsis and trailer" button,
    shown only while that slide is the visible one; nothing is requested from TMDB until a button is pressed.
    """
    slides = [(dict(movie), note) for movie, note in slides]
    if not slides:
        return
    clicked = None
    clicked_index = 0
    with st.container(key="herobanner"):
        st.markdown(hero_carousel_html(slides), unsafe_allow_html=True)
        for index, (movie, _) in enumerate(slides):
            if st.button(
                "Synopsis and trailer",
                key=f"herobtn_{index}",
                type="primary",
                icon=":material/play_arrow:",
            ):
                clicked, clicked_index = movie, index
    with st.container(key="herojs"):     # the script that moves the banner (invisible, see styles.py)
        st.iframe(hero_script_js(), height=1)
    if clicked is not None:
        # the banner is a short list: after the last pick the arrows go back to the first
        ids = [int(m["movie_id"]) for m, _ in slides if not is_missing(m.get("movie_id"))]
        nav = DetailsNav(ids, wrap=True).at(clicked_index) if len(ids) == len(slides) else None
        open_movie_details(clicked, known_movie_ids, nav=nav)


def render_hero(movie, known_movie_ids=None, note: str | None = None, key_prefix: str = "hero_") -> None:
    """A banner with a single movie (kept for callers that have only one)."""
    render_hero_carousel([(movie, note)], known_movie_ids)


def render_poster_rail(
    movies,
    heading: str,
    key_prefix: str,
    known_movie_ids=None,
    notes=None,
    caption: str | None = None,
    limit: int = 10,
    tone: str = "a",
) -> None:
    """A horizontally scrolling row of compact cards (a "carousel"); every poster opens details."""
    if isinstance(movies, pd.DataFrame):
        movies = [row for _, row in movies.iterrows()]
    movies = list(movies)[:limit]
    if not movies:
        return
    notes = list(notes)[:limit] if notes is not None else [None] * len(movies)
    # a row is a short list: in the details window the arrows go round (last -> first)
    nav = _details_nav(movies, wrap=True)

    with st.container(key=f"band{tone}_{key_prefix}"):      # tone "a"/"b": bands alternate (see styles.py)
        st.markdown(rail_title_html(heading, caption), unsafe_allow_html=True)
        with st.container(horizontal=True, gap="medium", key=f"rail_{key_prefix}"):
            for position, (movie, note) in enumerate(zip(movies, notes)):
                render_movie_card(
                    movie, known_movie_ids, key_prefix, note, compact=True,
                    nav=nav.at(position) if nav else None,
                )


# Names used before T17, kept so nothing that imports them breaks.
def render_editorial_feature(movie, note: str | None = None) -> None:
    render_hero_carousel([(movie, note)])


def render_poster_carousel(movies, heading: str = "More to discover") -> None:
    render_poster_rail(movies, heading, key_prefix="carousel_")


def _details_nav(movies, wrap: bool) -> DetailsNav | None:
    """The details-window list for movies that are all drawn on screen (None if one has no id)."""
    ids = [movie.get("movie_id") for movie in movies]
    if not ids or any(is_missing(movie_id) for movie_id in ids):
        return None
    return DetailsNav([int(movie_id) for movie_id in ids], wrap=wrap)


def render_movie_grid(
    movies, known_movie_ids=None, key_prefix: str = "", per_row: int = 5, notes=None,
    nav: DetailsNav | None = None, scroll_anchor: str | None = None,
) -> None:
    """Draw movies (a DataFrame or a list of dicts) as rows of shared cards.

    `notes` is an optional list with one extra line per movie (or None).
    `nav` is the whole list these cards are a page of (ids, where this page starts, the page counter),
    so the details window can go on past the page; without it the window moves among the cards shown.
    `scroll_anchor` is the CSS selector of the section that holds this list (its title included): after the
    pager changes page, the section starts right under the top bar. Without it the first card is used.
    """
    if isinstance(movies, pd.DataFrame):
        movies = [row for _, row in movies.iterrows()]
    notes = notes if notes is not None else [None] * len(movies)
    reserve_note = any(notes)
    nav = nav or _details_nav(movies, wrap=False)
    # the viewer just changed page with the pager: start at the first movie of this page
    wants_scroll = st.session_state.pop(SCROLL_TO_LIST_KEY, False) and len(movies) > 0
    scroll_to_element(
        (scroll_anchor or f".st-key-mcard_{key_prefix}{_card_id(dict(movies[0]).get('movie_id'))}")
        if wants_scroll else None
    )
    for row_start in range(0, len(movies), per_row):
        columns = st.columns(per_row)
        row = zip(movies[row_start : row_start + per_row], notes[row_start : row_start + per_row])
        for offset, (column, (movie, note)) in enumerate(zip(columns, row)):
            with column:
                render_movie_card(
                    movie, known_movie_ids, key_prefix, note, reserve_note=reserve_note,
                    nav=nav.at(row_start + offset) if nav else None,
                )


def recommendation_card_data(
    item: dict, catalog_by_id: pd.DataFrame, top_score: float | None = None
) -> tuple[dict, str | None]:
    """Turn one API recommendation into (card fields, note) for the shared card.

    Card fields come from the catalog when the movie is there (poster, ratings,
    IMDb link); otherwise only what the API sent. The note is a friendly match label
    ("Best match", "Great match", ... compared with `top_score`, the best score of the list)
    or "Popular pick" for the popularity fallback.
    """
    movie = {"movie_id": item.get("movie_id"), "title": item.get("title")}
    movie_id = item.get("movie_id")
    if movie_id in catalog_by_id.index:
        movie = {**catalog_by_id.loc[movie_id].to_dict(), "movie_id": movie_id}

    if item.get("source") == "popular":
        note = "Popular pick"
    elif item.get("score") is not None:
        note = match_label(item["score"], top_score if top_score is not None else item["score"])
    else:
        note = None
    return movie, note
