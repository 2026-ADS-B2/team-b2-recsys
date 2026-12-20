"""Tests for the shared, de-duplicated background requests (no Streamlit, no network)."""
import threading
import time

from app.prefetch import cached_call, warm


def test_same_arguments_make_one_request_even_when_asked_twice_at_once():
    calls = []

    def slow_lookup(movie_id):
        calls.append(movie_id)
        time.sleep(0.1)
        return {"id": movie_id}

    first = cached_call(slow_lookup, 1, ttl=60)      # e.g. a prefetch
    second = cached_call(slow_lookup, 1, ttl=60)     # e.g. the window opening the same movie
    assert first is second
    assert first.result() == second.result() == {"id": 1}
    assert calls == [1]


def test_a_failed_request_is_tried_again():
    attempts = []

    def flaky_lookup(movie_id):
        attempts.append(movie_id)
        if len(attempts) == 1:
            raise RuntimeError("network down")
        return "ok"

    first = cached_call(flaky_lookup, 2, ttl=60)
    try:
        first.result()
    except RuntimeError:
        pass
    assert cached_call(flaky_lookup, 2, ttl=60).result() == "ok"
    assert len(attempts) == 2


def test_warming_swallows_errors():
    done = threading.Event()

    def broken():
        done.set()
        raise RuntimeError("boom")

    warm(broken)
    assert done.wait(2)
