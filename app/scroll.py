"""Scroll the page back to the top (used when a viewer enters the app)."""
import streamlit as st

_SCRIPT = """
<script>
(function () {
    const parent = window.parent;
    function toTop() {
        const main =
            parent.document.querySelector('[data-testid="stMain"]') ||
            parent.document.querySelector("section.main");
        if (main) { main.scrollTo({ top: 0, behavior: "instant" }); }
        parent.scrollTo({ top: 0, behavior: "instant" });
    }
    // the page is still being drawn for a moment (posters, banner), so repeat it a few times
    [0, 120, 350, 800].forEach((ms) => window.setTimeout(toTop, ms));
})();
</script>
"""


_NOTHING = "<script></script>"


def scroll_to_top_once_per_viewer(viewer) -> None:
    """Scroll to the top the first time this viewer (account or guest) is let in.

    The sign-in screen is long and the viewer scrolls down to it (e.g. to "Continue as guest");
    the next screen would otherwise open at that same height, with its title out of sight.
    The small iframe that runs the script sits in a hidden container (see styles.py). It is drawn on
    EVERY run (empty after the first one): an element that is there in one run and gone in the next
    changes the height of the page and makes it jump when the viewer rates a movie."""
    who = (viewer.get("type"), viewer.get("user_id"), viewer.get("username"))
    first_time = st.session_state.get("_scrolled_to_top_for") != who
    st.session_state["_scrolled_to_top_for"] = who
    with st.container(key="scrolljs_entry"):      # not "scrolljs": Recommended has its own container with that key
        st.iframe(_SCRIPT if first_time else _NOTHING, height=1)


_ELEMENT_SCRIPT = """
<script>
/* run %NONCE% */
(function () {
    const parent = window.parent;
    const doc = parent.document;
    const selector = %SELECTOR%;
    const gap = %GAP%;
    const onlyIfHidden = %IF_HIDDEN%;
    // a newer request cancels the older one, and so does the viewer: as soon as they scroll, press a key or
    // touch the page themselves, the page must never be pulled back (it felt like it jumped up while scrolling down)
    const token = (parent.__scrollToken = (parent.__scrollToken || 0) + 1);
    let cancelled = false;
    const events = ["wheel", "touchstart", "mousedown", "keydown"];
    function cancel() {
        cancelled = true;
        events.forEach((name) => doc.removeEventListener(name, cancel, true));
    }
    events.forEach((name) => doc.addEventListener(name, cancel, { capture: true, passive: true }));
    function go() {
        if (cancelled || parent.__scrollToken !== token) { return; }
        const el = doc.querySelector(selector);
        const main = doc.querySelector('[data-testid="stMain"]') || doc.querySelector("section.main");
        if (!el || !main) { return; }
        // the top bar floats over the page: leave exactly its height (plus a small gap) above the element
        const header = doc.querySelector('header[data-testid="stHeader"]');
        const mainTop = main.getBoundingClientRect().top;
        const covered = header ? Math.max(0, header.getBoundingClientRect().bottom - mainTop) : 0;
        const elTop = el.getBoundingClientRect().top;
        if (onlyIfHidden && elTop >= mainTop + covered && elTop <= mainTop + main.clientHeight * 0.6) { return; }
        const top = elTop - mainTop + main.scrollTop - covered - gap;
        if (Math.abs(main.scrollTop - top) < 2) { return; }
        main.scrollTo({ top: Math.max(0, top), behavior: "instant" });
    }
    // the page keeps changing for a moment (posters load, a banner or carousel above appears or goes), so
    // repeat it a few times. The timers belong to the page, not to this little iframe: Streamlit may swap the
    // iframe for an empty one in the next run, and its own timers would die with it.
    [0, 100, 250, 500, 900].forEach((ms) => parent.setTimeout(go, ms));
    parent.setTimeout(cancel, 1200);
})();
</script>
"""

SCROLL_TO_LIST_KEY = "_scroll_to_list"


def scroll_to_element(
    css_selector: str | None, gap: int = 14, key: str = "scrolljs_list", only_if_hidden: bool = False
) -> None:
    """Scroll so that the element matching `css_selector` starts right under the top bar (`gap` px below it).
    With None nothing moves, but the small hidden iframe is still drawn, so the page has the same height in
    every run (see above). Use a different `key` for every place on a page that calls this.
    With `only_if_hidden` the page only moves when the element is not already in the upper part of the screen.
    The movement stops as soon as the viewer scrolls or presses something themselves."""
    import json

    # The nonce makes every request a different document. Two page changes in a row would otherwise send the
    # exact same script, Streamlit would keep the iframe it already has, and nothing would scroll.
    nonce = st.session_state.get("_scroll_nonce", 0) + 1
    st.session_state["_scroll_nonce"] = nonce
    script = (
        _NOTHING if css_selector is None
        else _ELEMENT_SCRIPT.replace("%SELECTOR%", json.dumps(css_selector))
        .replace("%GAP%", str(int(gap))).replace("%NONCE%", str(nonce))
        .replace("%IF_HIDDEN%", "true" if only_if_hidden else "false")
    )
    with st.container(key=key):
        st.iframe(script, height=1)


def request_scroll_to_list() -> None:
    """A pager changed the page: the next run opens the new page at the start of its movies."""
    st.session_state[SCROLL_TO_LIST_KEY] = True


def forget_scroll_request() -> None:
    """Drop a request nobody used (e.g. the list was empty), so it cannot fire later by surprise."""
    st.session_state.pop(SCROLL_TO_LIST_KEY, None)
