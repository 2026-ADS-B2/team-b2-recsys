"""HTML pieces of the movie cards (Sprint 3 T17): titles are escaped, missing data does not break."""
from app.card_html import (
    hero_carousel_html,
    match_label,
    meta_line,
    poster_html,
    short_rating,
    title_html,
)

MOVIE = {
    "title": "Tom & Jerry <3",
    "year": 2021,
    "genres": ["Animation", "Comedy", "Family", "Fantasy"],
    "mean_rating": 3.456,
    "n_ratings": 12,
    "image_url": 'https://img/"x".jpg',
}


def test_titles_are_escaped_everywhere():
    for html in (title_html(MOVIE), poster_html(MOVIE), hero_carousel_html([(MOVIE, "Great match")])):
        assert "<3" not in html and "Tom & Jerry" not in html
        assert "Tom &amp; Jerry &lt;3" in html


def test_poster_url_cannot_break_out_of_the_attribute():
    assert 'src="https://img/&quot;x&quot;.jpg"' in poster_html(MOVIE)


def test_poster_has_alt_text_and_hover_panel():
    html = poster_html(MOVIE)
    assert 'alt="Poster for Tom &amp; Jerry &lt;3 (2021)"' in html
    assert "mc-overlay" in html and "Click for synopsis" in html
    assert "Animation, Comedy, Family" in html and "Fantasy" not in html
    # what is written under the card (year, title, score) is not repeated on the poster
    assert "★" not in html and "2021" not in html.replace("(2021)", "")


def test_meta_line_limits_genres_and_skips_missing_parts():
    assert meta_line(MOVIE, max_genres=2) == "2021 | Animation, Comedy"
    assert meta_line({"title": "x", "year": None, "genres": None}) == ""


def test_short_rating():
    assert short_rating(4.0, 3) == "★ 4.0"
    assert short_rating(None, 0) == "No ratings yet"


def test_card_without_any_data_still_renders():
    assert "Untitled movie" in poster_html({})


def test_match_label_is_relative_to_the_best_score_of_the_list():
    assert match_label(0.9, 0.9) == "Best match"
    assert match_label(0.8, 0.9) == "Great match"
    assert match_label(0.6, 0.9) == "Good match"
    assert match_label(0.2, 0.9) == "Worth a look"
    assert match_label(None, 0.9) is None and match_label(0.5, 0) is None


def test_hero_carousel_has_one_slide_and_one_number_per_movie_and_the_first_is_active():
    html = hero_carousel_html([(MOVIE, None), (MOVIE, "Good match"), (MOVIE, None)])
    assert html.count('class="hero-slide') == 3
    assert html.count('class="hero-slide is-active"') == 1 and 'class="hero-slide is-active" style="--i:0"' in html
    assert html.count('class="hero-dot') == 3 and 'aria-label="Show top pick 3 of 3"' in html
    assert "hero-prev" in html and "hero-next" in html          # arrows at the sides: skip ahead or back
    assert html.index("hero-next") < html.index("hero-controls")  # the arrows are not inside the numbers row
    assert "Your top 3 to watch · No. 3" in html
    assert hero_carousel_html([]) == ""


def test_hero_script_moves_the_banner_by_itself_and_on_click():
    from app.card_html import hero_script_js

    js = hero_script_js(5)
    assert "' + 5 + '" in js and "setInterval" in js                  # automatic change every 5 s
    assert "hero-prev" in js and "hero-next" in js and "hero-dot" in js
    assert "hero-poster" in js and "hero-title" in js            # clicking the picture or title opens the details
    assert "prefers-reduced-motion" in js and ":hover" in js     # still, when asked or when the pointer is on it


def test_hero_slide_uses_the_backdrop_when_there_is_one_and_the_poster_otherwise():
    from app.card_html import hero_slide_html

    movie = {"title": "Heat", "image_url": "https://x/poster.jpg"}
    assert 'class="hero-bg" src="https://x/poster.jpg"' in hero_slide_html(movie, None, 0, 1)
    with_backdrop = hero_slide_html({**movie, "backdrop_url": "https://x/wide.jpg"}, None, 0, 1)
    assert 'class="hero-bg hero-backdrop" src="https://x/wide.jpg"' in with_backdrop
