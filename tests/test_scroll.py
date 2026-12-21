"""The scroll helpers must draw the same elements in every run (a page whose height changes between runs jumps)."""
from streamlit.testing.v1 import AppTest


def test_scroll_to_top_iframe_is_drawn_on_the_first_run_and_on_the_next_ones():
    def app():
        import streamlit as st
        from app.scroll import scroll_to_top_once_per_viewer

        scroll_to_top_once_per_viewer({"type": "guest", "user_id": None, "username": None})
        st.session_state["runs"] = st.session_state.get("runs", 0) + 1

    at = AppTest.from_function(app).run()
    first = len(at.get("iframe"))
    at.run()
    assert first == 1
    assert len(at.get("iframe")) == first          # same layout: nothing appears or disappears


def test_scroll_to_list_iframe_is_there_with_and_without_a_request():
    def app():
        import streamlit as st
        from app.scroll import scroll_to_element

        scroll_to_element(".st-key-mcard_1" if st.session_state.get("go") else None)

    at = AppTest.from_function(app).run()
    without = len(at.get("iframe"))
    at.session_state["go"] = True
    at.run()
    assert without == 1 and len(at.get("iframe")) == 1
