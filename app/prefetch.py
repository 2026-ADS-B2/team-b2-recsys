"""Background loading of movie details, so the neighbouring movies of the details window are ready.

No Streamlit in here: the functions run in worker threads. `cached_call` runs a function once per
arguments (and keeps the answer for `ttl` seconds), shared by every session of the app; whoever asks while
the answer is still on its way (the window, or a prefetch started a moment before) waits for the same
request instead of making a second one. A call that raised is not kept, so it is tried again next time.
"""
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor

MAX_ENTRIES = 3000

_lock = threading.Lock()
_calls: dict = {}
_fetch_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="fetch")
_warm_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="warm")   # separate: warming waits for the fetch pool


def cached_call(fn, *args, ttl: float) -> Future:
    """A Future for fn(*args): the stored one while it is fresh and did not fail, otherwise a new request."""
    key = (fn.__name__,) + args
    now = time.time()
    with _lock:
        entry = _calls.get(key)
        if entry and now - entry[0] < ttl and not (entry[1].done() and entry[1].exception() is not None):
            return entry[1]
        future = _fetch_pool.submit(fn, *args)
        _calls[key] = (now, future)
        if len(_calls) > MAX_ENTRIES:       # forget the oldest finished answers
            for old_key, (_, old) in sorted(_calls.items(), key=lambda item: item[1][0])[:500]:
                if old.done():
                    del _calls[old_key]
    return future


def warm(fn, *args) -> None:
    """Run fn(*args) in the background and ignore the result and any error (it is only a head start)."""
    def run():
        try:
            fn(*args)
        except Exception:  # noqa: BLE001
            pass
    _warm_pool.submit(run)
