"""TMDB helpers for the details window (Sprint 3 T17): no network is used."""
import pytest
import requests

from src.data import tmdb


def test_tmdb_id_from_url():
    assert tmdb.tmdb_id_from_url("https://www.themoviedb.org/movie/603") == 603
    assert tmdb.tmdb_id_from_url("https://www.themoviedb.org/movie/603/") == 603
    assert tmdb.tmdb_id_from_url(None) is None
    assert tmdb.tmdb_id_from_url(float("nan")) is None
    assert tmdb.tmdb_id_from_url("https://www.themoviedb.org/movie/abc") is None


def test_token_from_env():
    assert tmdb.token_from_env({"TMDB_READ_ACCESS_TOKEN": " abc "}) == "abc"
    assert tmdb.token_from_env({}) is None
    assert tmdb.token_from_env({"TMDB_READ_ACCESS_TOKEN": "  "}) is None


def test_pick_trailer_prefers_official_trailer_on_youtube():
    videos = [
        {"site": "Vimeo", "key": "v", "type": "Trailer"},
        {"site": "YouTube", "key": "teaser", "type": "Teaser", "official": True},
        {"site": "YouTube", "key": "fan", "type": "Trailer", "official": False},
        {"site": "YouTube", "key": "official", "type": "Trailer", "official": True},
        {"site": "YouTube", "key": "clip", "type": "Clip"},
    ]
    assert tmdb.pick_trailer(videos) == "official"
    assert tmdb.pick_trailer([{"site": "YouTube", "key": "c", "type": "Clip"}]) is None
    assert tmdb.pick_trailer([]) is None


def test_parse_details_keeps_only_what_the_window_shows():
    payload = {
        "overview": " A hacker learns the truth. ",
        "tagline": "",
        "runtime": 136,
        "credits": {"cast": [{"name": f"Actor {i}"} for i in range(10)]},
        "budget": 63_000_000,
        "revenue": 0,
        "production_countries": [{"name": "United States of America"}],
        "spoken_languages": [{"english_name": "English"}],
    }
    payload["credits"]["crew"] = [
        {"name": "Lana Wachowski", "job": "Director", "department": "Directing"},
        {"name": "Lilly Wachowski", "job": "Director", "department": "Directing"},
        {"name": "Someone", "job": "Gaffer", "department": "Lighting"},
    ]
    details = tmdb.parse_details(payload)
    assert details["overview"] == "A hacker learns the truth."
    assert details["runtime"] == 136
    assert details["cast"] == [f"Actor {i}" for i in range(tmdb.MAX_CAST)]
    assert details["directors"] == ["Lana Wachowski", "Lilly Wachowski"]
    assert details["budget"] == "$63M" and details["revenue"] is None
    assert details["countries"] == ["United States of America"] and details["language"] == "English"
    assert tmdb.parse_details({})["runtime"] is None


def test_youtube_links():
    assert tmdb.youtube_watch_url("abc") == "https://www.youtube.com/watch?v=abc"
    url = tmdb.youtube_search_url("Tom & Jerry", 2021)
    assert "Tom+%26+Jerry+2021+official+trailer" in url


class FakeSession:
    def __init__(self, response=None, error=None):
        self.response, self.error, self.calls = response, error, []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if self.error:
            raise self.error
        return self.response


class FakeResponse:
    def __init__(self, payload, status_ok=True):
        self.payload, self.status_ok = payload, status_ok

    def raise_for_status(self):
        if not self.status_ok:
            raise requests.HTTPError("401")

    def json(self):
        return self.payload


def test_fetch_details_sends_the_token_and_parses_the_answer():
    session = FakeSession(FakeResponse({"overview": "ok", "runtime": 90}))
    details = tmdb.fetch_details(603, "tok", session=session)
    url, kwargs = session.calls[0]
    assert url.endswith("/movie/603")
    assert kwargs["headers"]["Authorization"] == "Bearer tok"
    assert details["overview"] == "ok"


@pytest.mark.parametrize("session", [
    FakeSession(error=requests.ConnectionError("offline")),
    FakeSession(FakeResponse({}, status_ok=False)),
    FakeSession(FakeResponse(["not", "a", "dict"])),
])
def test_fetch_details_turns_every_failure_into_tmdb_error(session):
    with pytest.raises(tmdb.TmdbError):
        tmdb.fetch_details(1, "tok", session=session)


# --- banner backdrop (Cinematic Aurora) ----------------------------------------------------------

class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


class _FakeSession:
    def __init__(self, payload):
        self.payload = payload

    def get(self, *args, **kwargs):
        return _FakeResponse(self.payload)


def test_backdrop_url_is_built_from_the_tmdb_path_or_none():
    from src.data.tmdb import fetch_backdrop_url

    assert fetch_backdrop_url(603, "t", session=_FakeSession({"backdrop_path": "/abc.jpg"})) == (
        "https://image.tmdb.org/t/p/w1280/abc.jpg"
    )
    assert fetch_backdrop_url(603, "t", session=_FakeSession({"backdrop_path": None})) is None
