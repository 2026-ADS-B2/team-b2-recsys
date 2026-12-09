"""Account creation form for the movie app (Sprint 3 T2).

Log in, log out and guest entry are added in later tasks (T3, T4).
"""
import streamlit as st

from src.storage.users import RegistrationError, register_user


def render_register_form() -> None:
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
        st.success("Account created! You can now use it to log in.")
