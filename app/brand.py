"""The name of the app, in one place (login screen, top bar, browser tab)."""

BRAND_NAME = "Moviemap"
BRAND_PARTS = ("Movie", "map")            # shown in two colours: Movie + map
BRAND_TAGLINE = "Rate a few films. We chart what to watch next."


def brand_html(css_class: str) -> str:
    """The brand as a <p>, with the second half in the warm accent."""
    first, second = BRAND_PARTS
    return f'<p class="{css_class}">{first}<span class="brand-map">{second}</span></p>'
