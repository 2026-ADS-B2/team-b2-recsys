"""The "Previous / Page x of y / Next" row under every movie list (Sprint 3 T17)."""
import streamlit as st


def render_pager(page: int, total_pages: int, key_prefix: str = "pager", previous_key=None, next_key=None) -> int:
    """Draw the centred pager and return the page to show next (the same page when nothing was clicked)."""
    new_page = page
    with st.container(key=f"pager_{key_prefix}"):
        _, previous_col, page_col, next_col, _ = st.columns([3, 2, 2, 2, 3], vertical_alignment="center")
        if previous_col.button("Previous", key=previous_key, disabled=page <= 1, width="stretch"):
            new_page = page - 1
        page_col.markdown(f'<p class="pager-text">Page {page} of {total_pages}</p>', unsafe_allow_html=True)
        if next_col.button("Next", key=next_key, disabled=page >= total_pages, width="stretch"):
            new_page = page + 1
    return new_page
