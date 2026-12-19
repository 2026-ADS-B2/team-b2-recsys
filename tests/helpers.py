"""Shared helpers for asserting Streamlit-rendered HTML."""
import html
import re


def movie_card_text(at, class_name: str) -> list[str]:
    """Return readable text from a movie-card element with the given CSS class."""
    values = []
    for element in at.markdown:
        classes = re.findall(r'class=["\']([^"\']*)["\']', element.value)
        if not any(class_name in value.split() for value in classes):
            continue
        text = re.sub(r"<[^>]*>", "", element.value)
        values.append(html.unescape(text).strip())
    return values
