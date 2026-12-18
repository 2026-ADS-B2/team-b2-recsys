import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.genre_filter import genre_select
from app.movie_card import recommendation_card_data, render_movie_grid
from app.ratings_state import load_viewer_ratings
from app.recommendations import format_refresh_time, paginate_recommendations
from app.refresh import refresh_recommendations
from app.year_filter import year_select
from src.data.catalog import load_catalog
from src.data.movie_filters import available_genres, available_years, filter_items


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

st.title("Recommended")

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
    st.subheader("Top picks for you")
    # movies rated since the last refresh are hidden right away
    search_query = st.text_input("Search by title", key="recommended_title_search")

    unrated_items = [
        item for item in result["items"]
        if item["movie_id"] not in current_ratings
    ]
    # S3 T12/T13: genre and year choices come from the current recommendations only
    genres_by_id = catalog_by_id["genres"]
    years_by_id = catalog_by_id["year"]
    genre_col, year_col = st.columns([3, 1])
    with genre_col:
        selected_genres = genre_select(
            available_genres(genres_by_id.get(item["movie_id"]) for item in unrated_items),
            key="recommended_genres",
        )
    with year_col:
        selected_year = year_select(
            available_years(years_by_id.get(item["movie_id"]) for item in unrated_items),
            key="recommended_year",
        )

    current_filters = (search_query, tuple(sorted(selected_genres)), selected_year)
    if st.session_state.get("recommended_search_query") != current_filters:
        st.session_state.recommended_search_query = current_filters
        st.session_state.recommended_page = 1

    filtered_items = filter_items(
        unrated_items, genres_by_id, search_query, selected_genres,
        year=selected_year, years_by_id=years_by_id,
    )

    if not filtered_items:
        st.info("No recommendations match your search, genre and year filters. Try changing or clearing them.")
    else:
        page_items, current_page, total_pages = paginate_recommendations(
            filtered_items,
            st.session_state.get("recommended_page", 1),
        )
        st.session_state.recommended_page = current_page

        cards = [recommendation_card_data(item, catalog_by_id) for item in page_items]
        render_movie_grid(
            [movie for movie, _ in cards],
            set(catalog_by_id.index),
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