"""Text and HTML pieces of the movie cards (Sprint 3 T8, restyled in T17).

Everything here is a plain function without Streamlit, so it can be tested directly.
Every value that comes from the data is escaped with `html.escape` before it goes into markup,
so a title like `Tom & Jerry <3` cannot break a card.
"""
import re
from html import escape

import pandas as pd

from src.data.catalog import PLACEHOLDER_IMAGE
from src.data.movie_filters import movie_genres

# MovieLens writes "Matrix, The" -> we show "The Matrix"
ARTICLES = ("The", "A", "An", "Les", "La", "Le", "Il", "Das", "Der", "Die", "El", "Los", "Las")
TRAILING_ARTICLE = re.compile(r"^(?P<name>.+), (?P<article>" + "|".join(ARTICLES) + r")(?P<rest> \(.*\))?$")

MAX_OVERLAY_GENRES = 3


def is_missing(value) -> bool:
    """True for None, NaN, pd.NA and empty strings."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):  # lists / arrays are not "missing"
        return False


def normalize_title(title, year=None) -> str:
    """'Matrix, The' + 1999 -> 'The Matrix (1999)'. Missing title -> 'Untitled movie'."""
    if is_missing(title):
        return "Untitled movie"
    title = str(title).strip()
    match = TRAILING_ARTICLE.match(title)
    if match:
        title = f"{match['article']} {match['name']}{match['rest'] or ''}"
    if not is_missing(year):
        title = f"{title} ({int(year)})"
    return title


def rating_summary(mean_rating, n_ratings) -> str:
    """'★ 4.1 (329 ratings)', or 'No ratings yet' when there is nothing to show."""
    if is_missing(n_ratings) or int(n_ratings) <= 0 or is_missing(mean_rating):
        return "No ratings yet"
    n = int(n_ratings)
    return f"★ {float(mean_rating):.1f} ({n:,} rating{'' if n == 1 else 's'})"


def match_label(score, top_score) -> str | None:
    """A friendly word instead of the raw model score (which only means something inside one list).

    The score is compared with the best score of the same list: 'Best match', 'Great match',
    'Good match' or 'Worth a look'. None when there is no usable score.
    """
    if is_missing(score) or is_missing(top_score) or float(top_score) <= 0:
        return None
    ratio = float(score) / float(top_score)
    if ratio >= 0.999:
        return "Best match"
    if ratio >= 0.85:
        return "Great match"
    if ratio >= 0.6:
        return "Good match"
    return "Worth a look"


def short_rating(mean_rating, n_ratings) -> str:
    """'★ 4.1' (short form), or 'No ratings yet'."""
    if is_missing(n_ratings) or int(n_ratings) <= 0 or is_missing(mean_rating):
        return "No ratings yet"
    return f"★ {float(mean_rating):.1f}"


def poster_url(url) -> str:
    """The poster URL, or the shared placeholder when it is missing."""
    return PLACEHOLDER_IMAGE if is_missing(url) else str(url)


def imdb_link(url):
    """The IMDb URL, or None when the movie has no IMDb id."""
    return None if is_missing(url) else str(url)


def year_text(year) -> str:
    return "" if is_missing(year) else str(int(year))


def meta_line(movie: dict, max_genres: int | None = None, separator: str = " | ") -> str:
    """'1999 | Action, Sci-Fi' (plain text, not escaped); parts that are missing are left out."""
    genres = movie_genres(movie.get("genres"))
    if max_genres is not None:
        genres = genres[:max_genres]
    year = year_text(movie.get("year"))
    genre_text = ", ".join(genres)
    return separator.join(part for part in (year, genre_text) if part)


def poster_html(movie: dict, note: str | None = None) -> str:
    """The poster with a panel that fades in when the pointer RESTS on the card (see styles.py:
    a short delay keeps it from flashing while the pointer just passes by) and is always visible on
    touch screens. The panel only adds what is not written under the card (genres and a hint to
    open the details), so nothing appears twice. It is hidden from screen readers; the card's own
    text and the details button carry the information."""
    title = escape(normalize_title(movie.get("title"), movie.get("year")))
    poster = escape(poster_url(movie.get("image_url")), quote=True)
    genres = escape(", ".join(movie_genres(movie.get("genres"))[:MAX_OVERLAY_GENRES]))
    lines = []
    if genres:
        lines.append(f'<p class="mc-overlay-genres">{genres}</p>')
    lines.append('<p class="mc-overlay-hint">Click for synopsis and trailer</p>')
    return (
        f'<div class="mc-poster">'
        f'<img src="{poster}" alt="Poster for {title}" loading="lazy">'
        f'<div class="mc-overlay" aria-hidden="true">{"".join(lines)}</div>'
        f'</div>'
    )


def title_html(movie: dict) -> str:
    title = escape(normalize_title(movie.get("title"), movie.get("year")))
    return f'<div class="movie-card-title">{title}</div>'


def rating_html(movie: dict) -> str:
    text = escape(rating_summary(movie.get("mean_rating"), movie.get("n_ratings")))
    return f'<p class="frame-rating">{text}</p>'


def note_html(note: str | None) -> str:
    """The small badge under a card ('Great match', 'Popular pick'); empty when there is no note."""
    return f'<p class="mc-note">{escape(note)}</p>' if note else ""


def eyebrow_html(text: str) -> str:
    return f'<p class="eyebrow">{escape(text)}</p>'


def rail_title_html(text: str, caption: str | None = None) -> str:
    caption = caption[:1].upper() + caption[1:] if caption else caption
    extra = f'&nbsp;<span class="rail-caption">{escape(caption)}</span>' if caption else ""
    return f'<h2 class="rail-title">{escape(text)}{extra}</h2>'


HERO_SECONDS = 7   # how long each slide of the banner stays on screen before it moves on by itself


def hero_slide_html(movie: dict, note: str | None, index: int, total: int) -> str:
    """One slide of the banner: blurred poster as the background, the sharp poster on the right,
    title, meta line, rating and a chip. Uses the poster that is already in the catalog.
    The first slide starts as `is-active`; the script of `hero_script_js` moves that class around."""
    title = escape(normalize_title(movie.get("title")))   # the year is in the meta line
    poster = escape(poster_url(movie.get("image_url")), quote=True)
    backdrop = None if is_missing(movie.get("backdrop_url")) else escape(str(movie["backdrop_url"]), quote=True)
    meta = escape(meta_line(movie))
    rating = escape(rating_summary(movie.get("mean_rating"), movie.get("n_ratings")))
    chip = f'<span class="chip chip-accent">{escape(note)}</span>' if note else ""
    meta_html = f'<p class="hero-meta">{meta}</p>' if meta else ""
    active = " is-active" if index == 0 else ""
    return (
        f'<div class="hero-slide{active}" style="--i:{index}">'
        f'<div class="hero-art" aria-hidden="true">'
        f'<img class="hero-bg{" hero-backdrop" if backdrop else ""}" src="{backdrop or poster}" alt="">'
        f'<div class="hero-shade"></div></div>'
        f'<img class="hero-poster" src="{poster}" alt="Poster for {title}">'
        f'<div class="hero-copy">'
        f'<p class="eyebrow">Your top {total} to watch · No. {index + 1}</p>'
        f'<h2 class="hero-title">{title}</h2>'
        f'{meta_html}'
        f'<p class="hero-rating">{rating}</p>'
        f'<div class="hero-chips">{chip}</div>'
        f'</div></div>'
    )


def hero_controls_html(total: int) -> str:
    """Arrows at the two sides of the banner and the numbers 1..n under it: the viewer can skip ahead
    (or back) at any time, or jump straight to a top pick. The clicks are handled by the script of
    `hero_script_js` (the markup has no inline handlers)."""
    numbers = "".join(
        f'<button type="button" class="hero-dot{" is-active" if i == 0 else ""}" data-i="{i}" '
        f'aria-label="Show top pick {i + 1} of {total}">{i + 1}</button>'
        for i in range(total)
    )
    return (
        '<button type="button" class="hero-nav hero-prev" aria-label="Previous top pick">&#8249;</button>'
        '<button type="button" class="hero-nav hero-next" aria-label="Next top pick">&#8250;</button>'
        f'<div class="hero-controls">{numbers}</div>'
    )


def hero_carousel_html(slides: list[tuple[dict, str | None]]) -> str:
    """The banner for the best recommendations: it moves on by itself and the viewer can skip ahead.

    Only the markup lives here; the timer and the clicks are in `hero_script_js`. Without the script the
    first slide (and its "Synopsis and trailer" button) simply stays on screen.
    """
    total = len(slides)
    if total == 0:
        return ""
    return (
        "".join(hero_slide_html(movie, note, i, total) for i, (movie, note) in enumerate(slides))
        + hero_controls_html(total)
    )


def hero_script_js(seconds: int = HERO_SECONDS) -> str:
    """A small script, installed once in the page, that drives the banner.

    * every `seconds` the next slide is shown (not while the pointer is on the banner or the keyboard focus is in it,
      and never with `prefers-reduced-motion`);
    * the arrows and the numbers move to another slide at once and restart the timer;
    * a click on the picture or the title of the shown slide opens its details (same as the button);
    * it marks the matching `herobtn_<i>` button (the Streamlit "Synopsis and trailer" button) as active;
    * it remembers the current slide, so a page rerun (opening the details window, rating a movie) does not
      send the banner back to slide 1.
    It runs inside the page itself (a <script> added by a tiny iframe), because Streamlit does not run
    scripts written with st.markdown.
    """
    return """
<script>
(function () {
  var P = window.parent, D = P.document;
  if (P.__moviemapHeroInstalled) { return; }
  var code = '(' + function (SECONDS) {
    var state = { i: 0, last: Date.now() };
    window.__moviemapHero = state;
    function banner() { return document.querySelector('[class*="st-key-herobanner"]'); }
    function apply() {
      var b = banner(); if (!b) { return; }
      var slides = b.querySelectorAll('.hero-slide'); if (!slides.length) { return; }
      if (state.i >= slides.length) { state.i = 0; }
      b.classList.add('js-hero');
      slides.forEach(function (el, k) { el.classList.toggle('is-active', k === state.i); });
      b.querySelectorAll('.hero-dot').forEach(function (el, k) { el.classList.toggle('is-active', k === state.i); });
      b.querySelectorAll('[class*="st-key-herobtn_"]').forEach(function (el) {
        el.classList.toggle('is-active', el.classList.contains('st-key-herobtn_' + state.i));
      });
    }
    function go(k) {
      var b = banner(); if (!b) { return; }
      var n = b.querySelectorAll('.hero-slide').length; if (!n) { return; }
      state.i = (k + n) % n; state.last = Date.now(); apply();
    }
    document.addEventListener('click', function (e) {
      // the picture and the title of the shown top pick open its details, like the button does
      var pick = e.target.closest && e.target.closest('.hero-slide.is-active .hero-poster, .hero-slide.is-active .hero-title');
      if (pick) {
        var open = document.querySelector('[class*="st-key-herobanner"] [class*="st-key-herobtn_"].is-active button');
        if (open) { open.click(); }
        return;
      }
      var t = e.target.closest && e.target.closest('.hero-nav, .hero-dot'); if (!t) { return; }
      if (t.classList.contains('hero-prev')) { go(state.i - 1); }
      else if (t.classList.contains('hero-next')) { go(state.i + 1); }
      else { go(parseInt(t.getAttribute('data-i'), 10) || 0); }
    });
    var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    setInterval(function () {
      var b = banner(); if (!b || reduced) { return; }
      if (b.matches(':hover') || b.querySelector(':focus-visible')) { state.last = Date.now(); return; }
      if (Date.now() - state.last >= SECONDS * 1000) { go(state.i + 1); }
    }, 500);
    // Streamlit redraws the banner on a rerun: put the remembered slide back
    new MutationObserver(function () {
      var b = banner(); if (!b) { return; }
      var active = b.querySelector('.hero-slide.is-active');
      var slides = b.querySelectorAll('.hero-slide');
      var btn = b.querySelector('[class*="st-key-herobtn_"].is-active');
      if (!b.classList.contains('js-hero') || !active || slides[state.i] !== active
          || !btn || !btn.classList.contains('st-key-herobtn_' + state.i)) { apply(); }
    }).observe(document.body, { childList: true, subtree: true });
    apply();
  } + ')(' + %SECONDS% + ');';
  var tag = D.createElement('script');
  tag.textContent = code;
  D.head.appendChild(tag);
  P.__moviemapHeroInstalled = true;
})();
</script>
""".replace("%SECONDS%", str(int(seconds)))
