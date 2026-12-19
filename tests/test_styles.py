"""The look of the app (Sprint 3 T17): contrast of the palette and accessibility rules in the CSS."""
import re
from pathlib import Path

import pytest

from app.styles import GLOBAL_CSS, PALETTE


def luminance(hex_color: str) -> float:
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("foreground", ["text", "muted", "accent-text", "gold", "detail"])
@pytest.mark.parametrize("background", ["bg", "surface", "surface-2"])
def test_text_colours_meet_wcag_aa(foreground, background):
    assert contrast(PALETTE[foreground], PALETTE[background]) >= 4.5


def test_text_on_the_accent_button_is_readable():
    assert contrast(PALETTE["on-accent"], PALETTE["accent"]) >= 4.5


def test_palette_in_python_matches_the_css_tokens():
    for name, value in PALETTE.items():
        assert re.search(rf"--{name}:\s*{value}", GLOBAL_CSS, re.IGNORECASE), name


def test_streamlit_theme_uses_the_same_colours():
    config = (Path(__file__).resolve().parents[1] / ".streamlit" / "config.toml").read_text().lower()
    for name in ("bg", "surface", "text", "detail"):
        assert PALETTE[name].lower() in config


def test_css_has_focus_ring_touch_targets_and_reduced_motion():
    assert ":focus-visible" in GLOBAL_CSS
    assert "min-height: 44px" in GLOBAL_CSS
    assert "prefers-reduced-motion: reduce" in GLOBAL_CSS
    assert "(hover: none)" in GLOBAL_CSS          # touch screens show the info panel always
    assert ":focus-within" in GLOBAL_CSS          # keyboard focus does what hover does
