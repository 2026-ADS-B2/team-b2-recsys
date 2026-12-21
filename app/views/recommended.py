import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.backdrops import with_backdrops
from app.card_html import rail_title_html
from app.details_nav import DetailsNav
from app.filter_bar import render_filter_bar
from app.movie_card import (
    recommendation_card_data,
    render_hero_carousel,
    render_movie_grid,
    render_poster_rail,
)
from app.page_header import page_header
from app.pager import render_pager
from app.ratings_state import load_viewer_ratings
from app.recommendations import format_refresh_ago, paginate_recommendations
from app.refresh import refresh_recommendations
from src.data.catalog import load_catalog
from src.data.movie_filters import available_genres, available_years, filter_items
from src.data.rails import genre_rails

TOP_PICKS = 10
HERO_SLIDES = 5      # the viewer's top 5 to watch: they rotate in the banner and can be skipped through
RECOMMENDED_PAGE_SIZE = 15   # same as the default of paginate_recommendations
GENRE_RAILS = 6      # "More <genre>" rows: the genres that appear most in this viewer's recommendations


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

if st.session_state.pop("scroll_recommended_to_top", False):
    # after an update: back to the top and the banner back to its first pick. The little iframe that
    # runs this lives in a hidden container (see styles.py), otherwise it shows as a white line.
    with st.container(key="scrolljs"):
        st.iframe(
            """
            <script>
            window.requestAnimationFrame(() => {
                const parent = window.parent;
                const main =
                    parent.document.querySelector('[data-testid="stMain"]') ||
                    parent.document.querySelector("section.main");

                if (main) {
                    main.scrollTo({ top: 0, behavior: "smooth" });
                } else {
                    parent.scrollTo({ top: 0, behavior: "smooth" });
                }
            });
            // the banner remembers its slide between reruns (see hero_script_js): start again from No. 1
            window.setTimeout(() => {
                const parent = window.parent;
                if (parent.__moviemapHero) {
                    parent.__moviemapHero.i = 0;
                    parent.__moviemapHero.last = Date.now();
                }
                const first = parent.document.querySelector('[class*="st-key-herobanner"] .hero-dot');
                if (first) { first.click(); }
            }, 400);
            </script>
            """,
            height=1,
        )

result = st.session_state.get("recommendations")
current_ratings = load_viewer_ratings()

page_header("Recommended", eyebrow="Made for you")

# S3 T16: the one button that refreshes the list from the latest ratings, and how fresh the list is.
status_col, refresh_col = st.columns([4, 1.4], vertical_alignment="center")
if result and result.get("refreshed_at"):
    n_rated = len(result.get("ratings", {}))
    status_col.markdown(
        f'<p class="status-line">Updated {format_refresh_ago(result["refreshed_at"])}, '
        f"based on the {n_rated} movie{'' if n_rated == 1 else 's'} you rated</p>",
        unsafe_allow_html=True,
    )
if refresh_col.button(
    "Update recommendations",
    key="refresh_recommendations",
    icon=":material/refresh:",
    width="stretch",
    disabled=not current_ratings,
    help="Get new recommendations from your current ratings",
):
    refresh_recommendations(catalog)
if result and result.get("ratings") is not None and result["ratings"] != current_ratings:
    st.markdown(
        '<p class="notice">You rated new movies since this list was made. '
        "Press <b>Update recommendations</b> to refresh it.</p>",
        unsafe_allow_html=True,
    )

# the banner goes on top, the filter bar right under it (it is drawn first in the code below
# because the banner only shows while no filter is active)
banner_area = st.container()
filter_area = st.container()

if not result:
    st.info("Rate a few movies and press Update recommendations to get your picks.")
elif result.get("fallback", False):
    st.info(
        "Unfortunately, the personalized recommendation service is unavailable "
        "at the moment. Enjoy our popular catalog in the meantime!"
    )
else:
    catalog_by_id = catalog.set_index("movie_id")
    known_ids = set(catalog_by_id.index)

    # movies rated since the last refresh are hidden right away
    unrated_items = [
        item for item in result["items"]
        if item["movie_id"] not in current_ratings
    ]
    # S3 T12/T13: genre and year choices come from the current recommendations only
    genres_by_id = catalog_by_id["genres"]
    years_by_id = catalog_by_id["year"]
    with filter_area:
        filters = render_filter_bar(
            "recommended",
            available_genres(genres_by_id.get(item["movie_id"]) for item in unrated_items),
            available_years(years_by_id.get(item["movie_id"]) for item in unrated_items),
        )

    if st.session_state.get("recommended_search_query") != filters.signature:
        st.session_state.recommended_search_query = filters.signature
        st.session_state.recommended_page = 1

    filtered_items = filter_items(
        unrated_items, genres_by_id, filters.query, filters.genres,
        year=filters.year, years_by_id=years_by_id,
    )

    if not filtered_items:
        st.info("No recommendations match your search, genre and year filters. Try changing or clearing them.")
    else:
        if not filters.active:
            # the magazine front page: the best pick, then rails (no extra API calls: the
            # posters and genres are already in the catalog)
            top_score = max((item.get("score") or 0) for item in filtered_items) or None
            card = lambda item: recommendation_card_data(item, catalog_by_id, top_score)  # noqa: E731
            with banner_area:
                render_hero_carousel(
                    with_backdrops([card(item) for item in filtered_items[:HERO_SLIDES]]), known_ids
                )

            top = [card(item) for item in filtered_items[HERO_SLIDES : HERO_SLIDES + TOP_PICKS]]
            render_poster_rail(
                [movie for movie, _ in top],
                "More picks for you",
                key_prefix="top_",
                known_movie_ids=known_ids,
                notes=[note for _, note in top],
                caption="ordered by how well they fit your taste",
                tone="a",
            )
            for number, (genre, items) in enumerate(
                genre_rails(
                    filtered_items[HERO_SLIDES:], genres_by_id, n_rails=GENRE_RAILS,
                    skip_ids={item["movie_id"] for item in filtered_items[: HERO_SLIDES + TOP_PICKS]},
                )
            ):
                picks = [card(item) for item in items]
                render_poster_rail(
                    [movie for movie, _ in picks],
                    f"More {genre}",
                    key_prefix=f"genre{number}_",
                    known_movie_ids=known_ids,
                    notes=[note for _, note in picks],
                    caption="from your recommendations",
                    tone="b" if number % 2 == 0 else "a",
                )

        page_items, current_page, total_pages = paginate_recommendations(
            filtered_items,
            st.session_state.get("recommended_page", 1),
            RECOMMENDED_PAGE_SIZE,
        )
        st.session_state.recommended_page = current_page

        with st.container(key="bandb_all"):
            st.markdown(
                rail_title_html("All recommendations" if not filters.active else "Results"),
                unsafe_allow_html=True,
            )
            st.caption(f"{len(filtered_items)} movie{'' if len(filtered_items) == 1 else 's'} for you")
            top_score = max((item.get("score") or 0) for item in filtered_items) or None
            cards = [recommendation_card_data(item, catalog_by_id, top_score) for item in page_items]
            render_movie_grid(
                [movie for movie, _ in cards],
                known_ids,
                key_prefix="rec_",
                notes=[note for _, note in cards],
                nav=DetailsNav(
                    [int(item["movie_id"]) for item in filtered_items],
                    offset=(current_page - 1) * RECOMMENDED_PAGE_SIZE, wrap=False,
                    page_key="recommended_page", page_size=RECOMMENDED_PAGE_SIZE,
                ),
                scroll_anchor=".st-key-bandb_all",
            )

        new_page = render_pager(
            current_page, total_pages, key_prefix="recommended",
            previous_key="recommended_previous", next_key="recommended_next",
        )
        if new_page != current_page:
            st.session_state.recommended_page = new_page
            st.rerun()
