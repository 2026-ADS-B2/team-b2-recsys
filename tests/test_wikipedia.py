"""Synopsis fallback from Wikipedia: picks the right article and never raises."""
import requests

from src.data.wikipedia import fetch_synopsis, pick_extract

PAGES = [
    {"index": 2, "title": "Matrix (mathematics)", "extract": "In mathematics, a matrix is a rectangular array."},
    {"index": 1, "title": "The Matrix", "extract": "The Matrix is a 1999 science fiction action film.\nIt stars Keanu Reeves."},
]


class FakeSession:
    def __init__(self, pages=None, error=None):
        self.pages, self.error = pages, error

    def get(self, url, **kwargs):
        if self.error:
            raise self.error
        pages = self.pages

        class Response:
            def raise_for_status(self):
                pass

            def json(self):
                return {"query": {"pages": pages}}

        return Response()


def test_picks_the_film_article_of_the_right_year():
    assert pick_extract(PAGES, 1999) == "The Matrix is a 1999 science fiction action film. It stars Keanu Reeves."
    assert pick_extract(PAGES, 2003) is None          # wrong year: better nothing than a wrong film


def test_fetch_synopsis_uses_the_session_and_survives_errors():
    assert fetch_synopsis("The Matrix", 1999, session=FakeSession(PAGES)).startswith("The Matrix is a 1999")
    assert fetch_synopsis("x", 1999, session=FakeSession(error=requests.ConnectionError())) is None
    assert fetch_synopsis("x", None, session=FakeSession([])) is None
