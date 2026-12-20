"""The heading block shared by every page (Sprint 3 T17): small caps label, serif title, one line."""
import re
from html import escape

import streamlit as st


def page_header(title: str, eyebrow: str | None = None, lede: str | None = None) -> None:
    """`title` is a real `st.title` (the page's h1); the label above and the line below are optional."""
    if eyebrow:
        st.markdown(f'<p class="eyebrow">{escape(eyebrow)}</p>', unsafe_allow_html=True)
    st.title(title)
    if lede:
        sentences = re.split(r"(?<=[.!?])\s+", lede.strip())
        text = "<br>".join(escape(sentence) for sentence in sentences)   # one sentence per line
        st.markdown(f'<p class="page-lede">{text}</p>', unsafe_allow_html=True)
