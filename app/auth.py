"""Entry screen and session identity for the movie app (Sprint 3 T2 and T3).

A logged-in viewer is stored as
    st.session_state.viewer == {"type": "account", "user_id": 7, "username": "anna"}

Other pages should call `require_viewer()` once at the top of the script and use
`viewer["user_id"]` to decide whose saved ratings to read and write.
"""
import streamlit as st

from src.storage.users import RegistrationError, authenticate, register_user

VIEWER_KEY = "viewer"

# Session keys that belong to one viewer and must not leak to the next one.
# "rating_<movie id>" star widgets are cleared separately by prefix.
ACCOUNT_STATE_KEYS = (
    "movie_ratings",
    "recommendations",
    "movie_page",
    "movie_filters",
)

LOGIN_ERROR = "Invalid username or password."


def get_viewer() -> dict | None:
    return st.session_state.get(VIEWER_KEY)


def _clear_viewer_state() -> None:
    """Remove everything that belongs to the current viewer from the session."""
    for key in list(st.session_state.keys()):
        if key in ACCOUNT_STATE_KEYS or key.startswith("rating_"):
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


def log_out() -> None:
    """Clear the account from the active session."""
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
    st.title("Movie Recommender 🎬")
    st.write("Log in or create an account to keep your ratings.")

    login_tab, register_tab = st.tabs(["Log in", "Create account"])
    with login_tab:
        _render_login_form()
    with register_tab:
        _render_register_form()


def render_account_sidebar(viewer: dict) -> None:
    """Show who is logged in and a log-out button (call inside the page script)."""
    with st.sidebar:
        st.caption(f"Logged in as **{viewer['username']}**")
        st.button("Log out", on_click=log_out, width="stretch")


def require_viewer() -> dict:
    """Return the current viewer, or show the entry screen and stop the script."""
    viewer = get_viewer()
    if viewer is None:
        render_entry_screen()
        st.stop()
    render_account_sidebar(viewer)
    return viewer
