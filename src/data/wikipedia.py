"""A synopsis from Wikipedia, used when TMDB has none (or no TMDB token is set).

Wikipedia needs no key, so the details window always has a chance to show some text. Only the
introduction of the best matching film article is used; it is checked to be about a film from the
right year, and anything that goes wrong simply returns None. No Streamlit code here, so it can be
tested on its own (a fake `session` replaces the network).
"""
import re

import requests

API_URL = "https://en.wikipedia.org/w/api.php"
TIMEOUT_SECONDS = 5
USER_AGENT = "MovieRecommenderStudentProject/1.0 (course project; synopsis lookup)"
MAX_SENTENCES = 3


def pick_extract(pages: list[dict], year=None) -> str | None:
    """The first page intro that is about a film (and about `year`, when known)."""
    for page in sorted(pages, key=lambda p: p.get("index", 0)):
        text = (page.get("extract") or "").strip()
        head = text[:400].lower()
        if not text or "film" not in head and "movie" not in head:
            continue
        if year and str(int(year)) not in text[:400] and str(int(year)) not in page.get("title", ""):
            continue
        return re.sub(r"\s+", " ", text)
    return None


def fetch_synopsis(title: str, year=None, session=None, timeout: float = TIMEOUT_SECONDS) -> str | None:
    """A few sentences about the film, or None when Wikipedia has nothing usable."""
    getter = session or requests
    query = f"{title} {int(year)} film" if year else f"{title} film"
    try:
        response = getter.get(
            API_URL,
            params={
                "action": "query", "format": "json", "formatversion": 2, "redirects": 1,
                "generator": "search", "gsrsearch": query, "gsrlimit": 4,
                "prop": "extracts", "exintro": 1, "explaintext": 1,
                "exsentences": MAX_SENTENCES, "exlimit": 4,
            },
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", [])
    except (requests.RequestException, ValueError, AttributeError, TypeError):
        return None
    return pick_extract(pages, year)
