import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.card_html import rail_title_html
from app.filter_bar import render_filter_bar
from app.movie_card import (
    recommendation_card_data,
    render_hero,
    render_movie_grid,
    render_poster_rail,
)
from app.page_header import page_header
from app.ratings_state import load_viewer_ratings
from app.recommendations import format_refresh_time, paginate_recommendations
from app.refresh import refresh_recommendations
from src.data.catalog import load_catalog
from src.data.movie_filters import available_genres, available_years, filter_items
from src.data.rails import genre_rails

TOP_PICKS = 10


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

if st.session_state.pop("scroll_recommended_to_top", False):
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
        </script>
        """,
        height=1,
    )

result = st.session_state.get("recommendations")
current_ratings = load_viewer_ratings()

page_header("Recommended", eyebrow="Made for you")

# S3 T16: explicit refresh from the latest ratings, and when the list was last refreshed.
status_col, refresh_col = st.columns([4, 1], vertical_alignment="center")
if result and result.get("refreshed_at"):
    n_rated = len(result.get("ratings", {}))
    status_col.caption(
        f"Last refreshed: {format_refresh_time(result['refreshed_at'])} · "
        f"based on {n_rated} rated movie{'' if n_rated == 1 else 's'}"
    )
    if result.get("ratings") is not None and result["ratings"] != current_ratings:
        status_col.caption("Your ratings have changed since then. Refresh to update the list.")
if refresh_col.button(
    "Refresh",
    key="refresh_recommendations",
    icon=":material/refresh:",
    width="stretch",
    disabled=not current_ratings,
    help="Get new recommendations from your current ratings",
):
    refresh_recommendations(catalog)

if not result:
    st.info("Rate some movies, then click Update recommendations.")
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
            hero_movie, hero_note = recommendation_card_data(filtered_items[0], catalog_by_id)
            render_hero(hero_movie, known_ids, hero_note)

            top = [recommendation_card_data(item, catalog_by_id) for item in filtered_items[1 : TOP_PICKS + 1]]
            render_poster_rail(
                [movie for movie, _ in top],
                "Top picks for you",
                key_prefix="top_",
                known_movie_ids=known_ids,
                notes=[note for _, note in top],
                caption="best match first",
            )
            for number, (genre, items) in enumerate(
                genre_rails(
                    filtered_items[1:], genres_by_id, n_rails=2,
                    skip_ids={item["movie_id"] for item in filtered_items[1 : TOP_PICKS + 1]},
                )
            ):
                picks = [recommendation_card_data(item, catalog_by_id) for item in items]
                render_poster_rail(
                    [movie for movie, _ in picks],
                    f"More {genre}",
                    key_prefix=f"genre{number}_",
                    known_movie_ids=known_ids,
                    notes=[note for _, note in picks],
                    caption="from your recommendations",
                )

        page_items, current_page, total_pages = paginate_recommendations(
            filtered_items,
            st.session_state.get("recommended_page", 1),
        )
        st.session_state.recommended_page = current_page

        st.markdown(
            rail_title_html("All recommendations" if not filters.active else "Results"),
            unsafe_allow_html=True,
        )
        st.caption(f"{len(filtered_items)} movie{'' if len(filtered_items) == 1 else 's'}")
        cards = [recommendation_card_data(item, catalog_by_id) for item in page_items]
        render_movie_grid(
            [movie for movie, _ in cards],
            known_ids,
            key_prefix="rec_",
            notes=[note for _, note in cards],
        )

        _, previous_col, page_col, next_col, _ = st.columns([5, 1, 2, 1, 5])

        if previous_col.button(
            "Previous",
            key="recommended_previous",
            disabled=current_page == 1,
        ):
            st.session_state.recommended_page = current_page - 1
            st.rerun()

        page_col.write(f"Page {current_page} of {total_pages}")

        if next_col.button(
            "Next",
            key="recommended_next",
            disabled=current_page == total_pages,
        ):
            st.session_state.recommended_page = current_page + 1
            st.rerun()
