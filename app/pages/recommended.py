import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.ratings_state import load_viewer_ratings
from app.recommendations import format_refresh_time, paginate_recommendations
from app.refresh import refresh_recommendations
from src.data.catalog import load_catalog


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
    unrated_items = [item for item in result["items"] if item["movie_id"] not in current_ratings]
    page_items, current_page, total_pages = paginate_recommendations(
        unrated_items,
        st.session_state.get("recommended_page", 1),
    )
    st.session_state.recommended_page = current_page

    for row_start in range(0, len(page_items), 5):
        card_columns = st.columns(5)
        for column, item in zip(
            card_columns, page_items[row_start : row_start + 5]
        ):
            with column.container(border=True):
                movie_id = item["movie_id"]
                if movie_id in catalog_by_id.index:
                    st.image(
                        catalog_by_id.at[movie_id, "image_url"],
                        width="stretch",
                    )
                st.markdown(f"**{item['title']}**")

                if item.get("source") == "popular":
                    st.caption("Popular pick")
                elif "score" in item:
                    st.caption(f"Match score: {item['score']:.2f}")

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