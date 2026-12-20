"""Entry screen and session identity for the movie app (Sprint 3 T2, T3, T4).

A viewer is either:
  * an account:  st.session_state.viewer == {"type": "account", "user_id": 7, "username": "anna"}
  * a guest:     st.session_state.viewer == {"type": "guest"}
Guests have no user id and nothing about them is ever written to the database.

The viewer's name and the log-out button are drawn by the top bar (`app/topbar.py`).
Other pages should call `require_viewer()` once at the top of the script and use
`is_guest(viewer)` / `viewer["user_id"]` to decide where ratings are stored.
"""
import streamlit as st

from app.brand import BRAND_TAGLINE, brand_html
from src.storage.users import RegistrationError, authenticate, register_user

VIEWER_KEY = "viewer"

# Session keys that belong to one viewer and must not leak to the next one.
# "rating_<movie id>" star widgets are cleared separately by prefix.
ACCOUNT_STATE_KEYS = (
    "movie_ratings",
    "recommendations",
    "movie_page",
    "movie_filters",
    "onboarding_complete",
    "_details_nav",
)

LOGIN_ERROR = "Invalid username or password."


def get_viewer() -> dict | None:
    return st.session_state.get(VIEWER_KEY)


def is_guest(viewer: dict | None) -> bool:
    return bool(viewer) and viewer["type"] == "guest"


def _clear_viewer_state() -> None:
    """Remove everything that belongs to the current viewer from the session."""
    for key in list(st.session_state.keys()):
        # star widgets: "rating_<id>", "rec_rating_<id>", "logged_rating_<id>", "dlg_rating_<id>"
        if key in ACCOUNT_STATE_KEYS or "rating_" in key:
            del st.session_state[key]


def _start_account_session(user) -> None:
    _clear_viewer_state()
    st.session_state[VIEWER_KEY] = {
        "type": "account",
        "user_id": user.id,
        "username": user.username,
    }
    # Only this account's data may be loaded from here on. Saved ratings are read from
    # the database by the rating storage code (S3 T5) using viewer["user_id"].
    # S3 T15: an account that finished onboarding before skips the Welcome screen.
    st.session_state["onboarding_complete"] = bool(user.onboarding_completed)


def _start_guest_session() -> None:
    _clear_viewer_state()
    st.session_state[VIEWER_KEY] = {"type": "guest"}
    st.session_state.movie_ratings = {}  # session-only, never persisted


def log_out() -> None:
    """Clear the account (or guest) from the active session."""
    _clear_viewer_state()
    st.session_state.pop(VIEWER_KEY, None)


def _render_login_form() -> None:
    with st.form("login_form"):
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        submitted = st.form_submit_button("Log in", type="primary")

    if submitted:
        user = authenticate(username, password)
        if user is None:
            st.error(LOGIN_ERROR)  # same message for unknown user and wrong password
        else:
            _start_account_session(user)
            st.rerun()


def _render_register_form() -> None:
    with st.form("register_form"):
        username = st.text_input(
            "Choose a username",
            key="register_username",
            help="3-30 characters: letters, numbers, dots, dashes, underscores.",
        )
        password = st.text_input(
            "Choose a password",
            type="password",
            key="register_password",
            help="At least 8 characters.",
        )
        confirm = st.text_input("Repeat the password", type="password", key="register_confirm")
        submitted = st.form_submit_button("Create account", type="primary")

    if not submitted:
        return

    if password != confirm:
        st.error("The two passwords do not match.")
        return

    try:
        register_user(username, password)
    except RegistrationError as error:
        for message in error.messages:
            st.error(message)
    else:
        st.success("Account created! Switch to the **Log in** tab to continue.")


def render_entry_screen() -> None:
    # Plain pages are hidden here: the viewer is not in the app yet, so no navigation is shown.
    # centred column: the screen is made for a desktop browser
    _, centre, _ = st.columns([1, 2.2, 1])
    with centre:
        st.markdown(
            brand_html("entry-brand")
            + '<h1 class="entry-title">Your next favourite film is a few ratings away.</h1>'
            f'<p class="entry-lede">{BRAND_TAGLINE} Log in to keep your ratings, or look around first.</p>',
            unsafe_allow_html=True,
        )

        login_tab, register_tab = st.tabs(["Log in", "Create account"])
        with login_tab:
            _render_login_form()
        with register_tab:
            _render_register_form()

        st.markdown(
            '<div class="guest-box"><p class="guest-title">Just browsing?</p>'
            '<p class="guest-text">You can try the app without an account. '
            "Your ratings will disappear when you close this tab.</p></div>",
            unsafe_allow_html=True,
        )
        if st.button("Continue as guest", key="guest_continue"):
            _start_guest_session()
            st.rerun()


def account_label(viewer: dict) -> str:
    """The short text shown next to the log-out button."""
    if is_guest(viewer):
        return "Guest mode"
    return f"Signed in as {viewer['username']}"


def account_hint(viewer: dict) -> str | None:
    """The explanation for the label above (shown as a tooltip), only needed for guests."""
    return "Ratings made as a guest are not saved. Create an account to keep them." if is_guest(viewer) else None


def logout_label(viewer: dict) -> str:
    return "Leave guest mode" if is_guest(viewer) else "Log out"


def require_viewer() -> dict:
    """Return the current viewer, or show the entry screen and stop the script."""
    viewer = get_viewer()
    if viewer is None:
        # Run the entry screen as the only (hidden) page: otherwise the Recommended / Popular /
        # Rated tabs of the previous viewer would stay on screen after leaving guest mode or logging out.
        st.navigation(
            [st.Page(render_entry_screen, title="Sign in", url_path="signin")],
            position="hidden",
        ).run()
        st.stop()
    return viewer
