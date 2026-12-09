import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.recommendations import paginate_recommendations
from src.data.catalog import load_catalog


@st.cache_data
def get_catalog():
    return load_catalog()


catalog = get_catalog()

st.title("Recommended")

if st.session_state.pop("scroll_recommended_to_top", False):
    st.components.v1.html(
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
        height=0,
    )

result = st.session_state.get("recommendations")

if not result:
    st.info("Rate some movies, then select Update recommendations.")
elif result.get("fallback", False):
    st.info(
        "Unfortunately, the personalized recommendation service is unavailable "
        "at the moment. Enjoy our popular catalog in the meantime!"
    )
else:
    catalog_by_id = catalog.set_index("movie_id")
    st.subheader("Recommended for you")
    page_items, current_page, total_pages = paginate_recommendations(
        result["items"],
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