"""The bar above every page once a viewer is in the app (Sprint 3 T17).

Brand on the left; on the right the signed-in viewer and the log-out button. The page links
(Recommended, Popular movies, Rated by you) are the top navigation of `st.navigation(position="top")`
in `movie_app.py`. The recommendations are refreshed with the button on the Recommended page.
"""
import streamlit as st

from app.auth import account_hint, account_label, is_guest, log_out, logout_label
from app.brand import brand_html


def render_topbar(viewer: dict, show_update: bool = False) -> None:
    """Draw the bar. (`show_update` is kept so old callers still work; there is no such button now.)"""
    with st.container(key="topbar"):
        brand_col, _, user_col, logout_col = st.columns([3, 5.4, 2.4, 1.6], vertical_alignment="center")
        brand_col.markdown(brand_html("brand"), unsafe_allow_html=True)
        # a disabled button: same component (and so same height and baseline) as the log-out button
        user_col.button(
            account_label(viewer),
            key="viewer_chip_guest" if is_guest(viewer) else "viewer_chip",
            disabled=True,
            help=account_hint(viewer),
            width="stretch",
        )
        logout_col.button(logout_label(viewer), key="logout", on_click=log_out, width="stretch")
