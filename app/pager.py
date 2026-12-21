"""The "First / Previous / Page x of y / Next / Last" row under every movie list (Sprint 3 T17)."""
import streamlit as st

from app.scroll import forget_scroll_request, request_scroll_to_list


def render_pager(page: int, total_pages: int, key_prefix: str = "pager", previous_key=None, next_key=None) -> int:
    """Draw the centred pager and return the page to show next (the same page when nothing was clicked).

    First and Last jump straight to the first / last page without going through the ones in between.
    """
    forget_scroll_request()     # the list above (drawn first) already used any earlier request
    new_page = page
    with st.container(key=f"pager_{key_prefix}"):
        _, first_col, previous_col, page_col, next_col, last_col, _ = st.columns(
            [1, 2, 2, 2.4, 2, 2, 1], vertical_alignment="center"
        )
        if first_col.button("\u00ab First", key=f"{key_prefix}_first", disabled=page <= 1, width="stretch"):
            new_page = 1
        if previous_col.button("Previous", key=previous_key, disabled=page <= 1, width="stretch"):
            new_page = page - 1
        page_col.markdown(f'<p class="pager-text">Page {page} of {total_pages}</p>', unsafe_allow_html=True)
        if next_col.button("Next", key=next_key, disabled=page >= total_pages, width="stretch"):
            new_page = page + 1
        if last_col.button("Last \u00bb", key=f"{key_prefix}_last", disabled=page >= total_pages, width="stretch"):
            new_page = total_pages
    if new_page != page:
        request_scroll_to_list()    # the next run starts the new page at the first movie, not at the bottom
    return new_page
