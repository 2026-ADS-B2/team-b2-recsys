"""The look of the movie app: "Moviemap Atlas" - warm charcoal paper, terracotta buttons, dusty-blue map details.

One stylesheet, injected once per run by `apply_global_styles()` and organised in numbered
sections. The theme colours are also in `.streamlit/config.toml`, so Streamlit's own widgets match.

Palette: warm charcoal backgrounds, terracotta accent, dusty "sea" blue for details (never green) and gold stars.
Softer than a neon-on-navy streaming look: cream text instead of pure white, no glowing colours.

Type: Fraunces (a serif, for headings, titles and numbers) and Inter (everything else), so titles, labels and body text are clearly different voices.

Class names used by the markup in `app/card_html.py`, `app/movie_card.py` and `app/movie_details.py`
(`mc-*` poster, `hero-*` banner, `rail-*` carousel, `dlg-*` details window) are defined here.
Streamlit containers created with `key=...` get the CSS class `st-key-<key>`; the styles use
`[class*="st-key-mcard_"]` and friends to reach them.
"""
import streamlit as st

PALETTE = {
    "bg": "#1B1713",
    "surface": "#272019",
    "surface-2": "#342B22",
    "line": "#463B2F",
    "text": "#F6EFE3",
    "muted": "#D3C8B6",
    "accent": "#A9481F",
    "accent-text": "#F0B38E",
    "on-accent": "#FFFFFF",
    "gold": "#F0C75E",
    "sky": "#8DB8D8",
    "detail": "#F6EFE3",
}

GLOBAL_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Fraunces:wght@500;600;700;800&display=swap');

/* =====================================================================
   1. TOKENS
   ===================================================================== */
:root {
    --bg: #1B1713;
    --surface: #272019;
    --surface-2: #342B22;
    --line: #463B2F;
    --line-strong: #6A5A48;
    --text: #F6EFE3;
    --muted: #D3C8B6;
    --accent: #A9481F;
    --accent-hover: #B9502A;
    --accent-text: #F0B38E;
    --accent-soft: #F5C7A8;
    --accent-dim: #4A2E1F;
    --on-accent: #FFFFFF;
    --gold: #F0C75E;
    --sky: #8DB8D8;
    --sky-soft: #C9DEEE;
    --sky-dim: rgba(141, 184, 216, 0.16);
    --focus: #FFD9B8;
    --radius: 12px;
    --font-body: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
    --font-display: 'Fraunces', Georgia, 'Times New Roman', serif;
    --ease: cubic-bezier(0.2, 0.7, 0.2, 1);
    --detail: #F6EFE3;
    color-scheme: dark;
}

/* =====================================================================
   2. PAGE SHELL
   ===================================================================== */
html { font-size: 13px; scrollbar-gutter: stable; }     /* same as theme.baseFontSize in .streamlit/config.toml (13 = about 81 % of Streamlit's 16): the page looked too big. Sizes are in rem so they follow it */
[data-testid="stMain"] { scrollbar-gutter: stable; }   /* the page does not shift sideways when the details window hides the scrollbar */

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background: var(--bg) !important;
    color: var(--text);
    font-family: var(--font-body);
}

.stApp::before {              /* a warm glow at the top plus a faint map grid that fades out */
    position: fixed;
    inset: 0 0 auto 0;
    z-index: 0;
    height: 37.14rem;
    pointer-events: none;
    content: "";
    background:
        radial-gradient(60% 100% at 25% -10%, rgba(217, 102, 58, 0.20), transparent 70%),
        radial-gradient(55% 100% at 90% -10%, rgba(141, 184, 216, 0.12), transparent 70%),
        linear-gradient(rgba(240, 199, 94, 0.045) 1px, transparent 1px) 0 0 / 72px 72px,
        linear-gradient(90deg, rgba(240, 199, 94, 0.045) 1px, transparent 1px) 0 0 / 72px 72px;
    -webkit-mask-image: linear-gradient(180deg, #000 30%, transparent 100%);
    mask-image: linear-gradient(180deg, #000 30%, transparent 100%);
}

header[data-testid="stHeader"] {
    background: rgba(27, 23, 19, 0.90);
    backdrop-filter: blur(14px);
    border-bottom: 1px solid var(--line);
}

.block-container {
    max-width: 122rem;
    padding: 5rem 2rem 4rem;
}

p, label, li { color: var(--text); line-height: 1.6; }
[data-testid="stMarkdownContainer"] p { font-size: 1.08rem; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--muted); }
hr { border-color: var(--line); }
a { color: var(--sky); }
a:hover { color: var(--sky-soft); }

/* =====================================================================
   3. TYPOGRAPHY
   ===================================================================== */
h1, h2, h3 {
    font-family: var(--font-display);
    color: var(--text);
    letter-spacing: -0.025em;
}

h1 {
    margin: 0;
    padding: 0 0 0.5rem;
    font-size: clamp(2.4rem, 4.6vw, 3.7rem);
    font-weight: 800;
    line-height: 1.02;
}

h3 { font-size: 1.5rem; font-weight: 700; }

.eyebrow {
    margin: 0 0 0.5rem !important;
    color: var(--accent-text) !important;
    font-size: 0.9rem;
    font-weight: 700;
    letter-spacing: 0.18em;
    text-transform: uppercase;
}

.page-lede {
    max-width: 60ch;
    margin: 0.2rem 0 1.6rem !important;
    color: var(--muted) !important;
    font-size: 1.15rem;
    line-height: 1.55;
}

[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { font-size: 0.95rem; }

/* =====================================================================
   4. TOP BAR (brand, signed-in viewer, update and log-out)
   ===================================================================== */
[class*="st-key-topbar"] {
    margin-bottom: 1.4rem;
    padding-bottom: 0.9rem;
    border-bottom: 1px solid var(--line);
}

.brand {
    margin: 0 !important;
    font-family: var(--font-display);
    font-size: 1.9rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    line-height: 1;
    color: var(--text) !important;
}

.brand::first-letter { color: var(--accent); }

.viewer-chip {
    display: inline-block;
    margin: 0 !important;
    padding: 0.4rem 0.9rem;
    color: var(--text) !important;
    font-size: 0.92rem;
    font-weight: 600;
    white-space: nowrap;
    background: var(--surface-2);
    border: 1px solid var(--line-strong);
    border-radius: 999px;
}

/* ---- login screen ---- */
.entry-brand {
    margin: 0 0 2.2rem !important;
    font-family: var(--font-display);
    font-size: 1.6rem;
    font-weight: 800;
    letter-spacing: -0.03em;
}

.entry-brand::first-letter { color: var(--accent); }

.entry-title {
    max-width: 16ch;
    margin: 0 0 0.9rem !important;
    font-family: var(--font-display);
    font-size: clamp(2.5rem, 5.4vw, 4.4rem);
    font-weight: 800;
    line-height: 1;
    letter-spacing: -0.035em;
}

.entry-lede {
    max-width: 48ch;
    margin: 0 0 1.8rem !important;
    color: var(--muted) !important;
    font-size: 1.2rem;
    line-height: 1.5;
}

[data-testid="stForm"] { max-width: 40rem; background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 1.4rem; }

.guest-box {
    max-width: 40rem;
    margin: 2.2rem 0 0.8rem;
    padding: 1rem 1.2rem;
    background: var(--surface);
    border-left: 4px solid var(--accent);
    border-radius: 0 12px 12px 0;
}

.guest-title { margin: 0 0 0.2rem !important; font-family: var(--font-display); font-size: 1.2rem; font-weight: 700; }
.guest-text { margin: 0 !important; color: var(--muted) !important; font-size: 1rem; }

/* =====================================================================
   5. BUTTONS
   ===================================================================== */
.stButton > button,
.stLinkButton > a,
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseLinkButton-secondary"] {
    min-height: 44px;
    color: var(--text) !important;
    font-weight: 600;
    background: transparent;
    border: 1px solid var(--line-strong);
    border-radius: 10px;
    transition: background-color 0.2s var(--ease), border-color 0.2s var(--ease),
                transform 0.2s var(--ease);
}

.stButton > button:hover,
.stLinkButton > a:hover {
    background: var(--surface-2);
    border-color: var(--accent);
    color: var(--text) !important;
}

.stButton > button[kind="primary"],
[data-testid="stBaseButton-primary"] {
    min-height: 44px;
    color: var(--on-accent) !important;
    background: var(--accent);
    border: 1px solid var(--accent);
    border-radius: 10px;
    font-weight: 700;
}

.stButton > button[kind="primary"]:hover,
[data-testid="stBaseButton-primary"]:hover {
    color: var(--on-accent) !important;
    background: var(--accent-hover);
    border-color: var(--accent-hover);
}

.stButton > button p,
.stButton > button span { color: inherit !important; }

.stButton > button:disabled {
    color: #A89B88 !important;           /* disabled: not required to meet contrast */
    background: var(--surface);
    border-color: var(--line);
}

:where(button, a, input, [role="button"], [tabindex]):focus-visible {
    outline: 3px solid var(--focus) !important;
    outline-offset: 2px;
}

/* =====================================================================
   6. FILTER BAR (search, genre, year, sort) AND INPUTS
   ===================================================================== */
[class*="st-key-filterbar"] {
    margin: 0.6rem 0 1.5rem;
    padding: 0.8rem 1rem 0.55rem;
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: 16px;
}

[data-testid="stWidgetLabel"] p { color: var(--muted); font-weight: 600; font-size: 0.85rem; }

.stTextInput input,
.stNumberInput input,
[data-baseweb="select"] > div {
    min-height: 44px;
    color: var(--text);
    background: var(--surface-2);
    border-color: var(--line-strong);
    border-radius: 10px;
}

[data-baseweb="tag"] {
    color: #F0D9C6;
    background: var(--accent-dim) !important;
    border-radius: 8px;
}

.stTextInput input::placeholder { color: var(--muted); opacity: 1; }

.stProgress > div > div > div > div { background-color: var(--sky); }
.stProgress [role="progressbar"], .stProgress > div > div > div { min-height: 0.71rem; border-radius: 999px; }

/* =====================================================================
   7. MOVIE CARD: poster, hover panel, title, stars
   ===================================================================== */
[class*="st-key-mcard_"] {
    position: relative;
    gap: 0.45rem;
    background: transparent;
}

.mc-poster {
    position: relative;
    z-index: 1;
    pointer-events: none;   /* hover is read from the invisible button above it: no grow/shrink loop */
    overflow: hidden;
    aspect-ratio: 2 / 3;
    background: var(--surface-2);
    border: 1px solid var(--line);
    border-radius: var(--radius);
    transition: transform 0.35s var(--ease), box-shadow 0.35s var(--ease), border-color 0.35s var(--ease);
}

/* the poster grows on hover, but only the fixed-size invisible button over it takes the pointer: a growing
   poster that covered its neighbour's edge used to make both cards flicker (the cursor "trembled") */
.mc-poster { pointer-events: none; }

.mc-poster img {
    display: block;
    width: 100%;
    height: 100%;
    object-fit: cover;
    transition: transform 0.6s var(--ease), filter 0.6s var(--ease);
}

/* The poster only grows (and the panel only appears) when the pointer RESTS on it: the delay
   applies when entering, so moving across the grid does not make everything jump around.
   Leaving is immediate. Keyboard focus has no delay. */
[class*="st-key-mcard_"]:has([class*="st-key-mopen_"]:hover) .mc-poster {
    z-index: 30;
    transform: scale(1.08);
    border-color: var(--accent);
    box-shadow: 0 26px 50px rgba(8, 5, 3, 0.30), 0 0 0 1px rgba(217, 102, 58, 0.42);
    transition-delay: 0.45s;
}

[data-testid="stColumn"]:has([class*="st-key-mopen_"]:hover),
[class*="st-key-mcard_"]:has([class*="st-key-mopen_"]:hover) { position: relative; z-index: 30; }

[class*="st-key-mcard_"]:focus-within .mc-poster {
    border-color: var(--accent);
    box-shadow: 0 18px 40px rgba(8, 5, 3, 0.26), 0 0 0 1px rgba(217, 102, 58, 0.42);
}

[class*="st-key-mcard_"]:has([class*="st-key-mopen_"]:hover) .mc-poster img,
[class*="st-key-mcard_"]:focus-within .mc-poster img {
    filter: brightness(0.7);
}

.mc-overlay {
    position: absolute;
    inset: auto 0 0 0;
    padding: 3rem 0.9rem 0.9rem;
    pointer-events: none;
    opacity: 0;
    transform: translateY(10px);
    transition: opacity 0.3s var(--ease), transform 0.3s var(--ease);
    background: linear-gradient(0deg, rgba(16, 12, 9, 0.97) 0%, rgba(16, 12, 9, 0.9) 55%,
                rgba(16, 12, 9, 0) 100%);
}

[class*="st-key-mcard_"]:has([class*="st-key-mopen_"]:hover) .mc-overlay {
    opacity: 1;
    transform: none;
    transition-delay: 0.45s;
}

[class*="st-key-mcard_"]:focus-within .mc-overlay { opacity: 1; transform: none; }

.mc-overlay p { margin: 0 0 0.25rem; color: var(--text) !important; font-size: 0.9rem; line-height: 1.35; }
.mc-overlay .mc-overlay-genres { font-family: var(--font-display); font-size: 1.02rem; font-weight: 700; }
.mc-overlay .mc-overlay-hint { color: var(--accent-soft) !important; font-size: 0.82rem; font-weight: 600; }

/* the real button laid over the whole poster: invisible, but keyboard- and screen-reader-friendly */
[class*="st-key-mopen_"] {
    position: absolute;
    top: 0;
    left: 0;
    z-index: 4;
    width: 100%;
    margin: 0;
    aspect-ratio: 2 / 3;
}

[class*="st-key-mopen_"] [data-testid="stButton"],
[class*="st-key-mopen_"] .stButton,
[class*="st-key-mopen_"] button {
    width: 100%;
    height: 100%;
    min-height: 0;
}

[class*="st-key-mopen_"] button {
    color: transparent !important;
    cursor: pointer;
    background: transparent !important;
    border: 0 !important;
    border-radius: var(--radius);
    box-shadow: none;
}

[class*="st-key-mopen_"] button p,
[class*="st-key-mopen_"] button span { font-size: 0; }

[class*="st-key-mopen_"] button:focus-visible {
    outline: 3px solid var(--focus) !important;
    outline-offset: -3px;
}

.movie-card-title {
    min-height: 2.8rem;
    margin: 0.9rem 0 0.25rem;
    color: var(--text);
    font-family: var(--font-display);
    font-size: 1.1rem;
    font-weight: 700;
    letter-spacing: -0.015em;
    line-height: 1.25;
}

p.frame-rating {
    margin: 0 0 0.4rem !important;
    color: var(--gold) !important;
    font-size: 0.92rem !important;
    font-weight: 600 !important;
}

p.mc-note {
    display: inline-block;
    margin: 0 0 0.4rem !important;
    padding: 0.15rem 0.6rem;
    color: var(--accent-soft) !important;
    font-size: 0.8rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    background: var(--accent-dim);
    border-radius: 999px;
}

[data-testid="stFeedback"] button { min-width: 44px; min-height: 44px; }
[data-testid="stFeedback"] button:hover,
[data-testid="stFeedback"] button:focus-visible { color: var(--gold); }

/* =====================================================================
   8. CAROUSEL ("rail"): one scrolling row of compact cards
   ===================================================================== */
h2.rail-title {
    display: flex;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 0.4rem 0.9rem;
    margin: 2.6rem 0 0.4rem;
    padding: 0;
    font-size: 1.9rem !important;
    font-weight: 800;
    line-height: 1.1;
}

.rail-caption {
    margin-left: 0.5rem;
    color: var(--muted);
    font-family: var(--font-body);
    font-size: 0.95rem;
    font-weight: 500;
    letter-spacing: 0;
}

[class*="st-key-rail_"] {
    flex-wrap: nowrap !important;
    overflow-x: auto;
    padding: 1.6rem 0.6rem 1.6rem;      /* room for the poster to grow on hover */
    scroll-snap-type: x proximity;
    scrollbar-color: var(--accent) var(--surface-2);
    scrollbar-width: thin;
}

[class*="st-key-rail_"] > * {
    flex: 0 0 clamp(11.43rem, 15vw, 15.71rem) !important;
    width: clamp(11.43rem, 15vw, 15.71rem) !important;
    min-width: 0 !important;
    scroll-snap-align: start;
}

[class*="st-key-rail_"] [class*="st-key-mcard_"] { width: 100%; }

.rail-card-title {
    display: -webkit-box;
    overflow: hidden;
    margin-top: 0.8rem;
    color: var(--text);
    font-family: var(--font-display);
    font-size: 1.02rem;
    font-weight: 700;
    line-height: 1.25;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
}

p.rail-card-rating {
    margin: 0.15rem 0 0.3rem !important;
    color: var(--gold) !important;
    font-size: 0.9rem;
    font-weight: 600;
}

/* =====================================================================
   9. HERO BANNER (best recommendation)
   ===================================================================== */
[class*="st-key-herobanner"] {
    --hp: clamp(1.4rem, 4vw, 3rem);
    position: relative;
    isolation: isolate;
    min-height: 28rem;
    margin: 0.4rem 0 1.2rem;
    overflow: hidden;
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: 24px;
}

/* Streamlit's wrappers must not become the positioning parent of the banner slides */
[class*="st-key-herobanner"] [data-testid="stElementContainer"],
[class*="st-key-herobanner"] [data-testid="stMarkdown"],
[class*="st-key-herobanner"] [data-testid="stMarkdownContainer"] { position: static; }

.hero-slide {
    position: absolute;
    inset: 0;
    opacity: 0;                         /* only the .is-active slide is shown (see hero_script_js) */
    visibility: hidden;
    transition: opacity 0.7s var(--ease), visibility 0.7s;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    padding: var(--hp) var(--hp) calc(var(--hp) + 3.6rem);
    isolation: isolate;
}

.hero-slide.is-active { opacity: 1; visibility: visible; }

.hero-art { position: absolute; inset: 0; overflow: hidden; }

.hero-bg {
    width: 100%;
    height: 100%;
    object-fit: cover;
    opacity: 0.55;
    filter: blur(34px) saturate(1.15);
    transform: scale(1.35);
}

.hero-shade {
    position: absolute;
    inset: 0;
    background:
        linear-gradient(90deg, rgba(18, 14, 10, 0.97) 6%, rgba(18, 14, 10, 0.74) 50%, rgba(18, 14, 10, 0.2) 100%),
        linear-gradient(0deg, rgba(18, 14, 10, 0.75), transparent 50%);
}

.hero-poster {
    position: absolute;
    top: 43%;                           /* leaves room under the poster for the skip controls */
    right: clamp(1.4rem, 6vw, 5rem);
    height: 68%;
    aspect-ratio: 2 / 3;
    object-fit: cover;
    background: var(--surface-2);
    border-radius: 14px;
    box-shadow: 0 30px 70px rgba(8, 5, 3, 0.28);
    transform: translateY(-50%) rotate(1.5deg);
}

.hero-copy { position: relative; z-index: 1; max-width: min(42.86rem, 60%); margin-left: 1.6rem; }

.hero-title {
    margin: 0.2rem 0 0.7rem !important;
    padding: 0;
    color: var(--text) !important;
    font-size: clamp(2.4rem, 5vw, 4.2rem);
    font-weight: 800;
    line-height: 1;
}

.hero-meta { margin: 0 0 0.4rem !important; color: var(--text) !important; font-size: 1.15rem; }
.hero-rating { margin: 0 0 0.9rem !important; color: var(--gold) !important; font-size: 1.1rem; font-weight: 700; }
.hero-chips { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.hero-chips:empty { display: none; }

/* one button per slide, shown only while its slide is the active one (the script marks it) */
[class*="st-key-herobtn_"] {
    position: absolute !important;
    left: calc(var(--hp) + 1.6rem);
    bottom: calc(var(--hp) + 0.2rem);
    z-index: 3;
    width: fit-content !important;
    opacity: 0;
    visibility: hidden;
}
[class*="st-key-herobtn_"].is-active,
[class*="st-key-herobanner"]:not(.js-hero) .st-key-herobtn_0 { opacity: 1; visibility: visible; }

/* skip controls: arrows at the two sides, the numbers 1..n bottom right under the poster */
.hero-controls {
    position: absolute;
    right: var(--hp);
    bottom: calc(var(--hp) + 0.2rem);
    z-index: 4;
    display: flex;
    align-items: center;
    gap: 0.4rem;
}

.hero-nav, .hero-dot {
    min-width: 44px;
    min-height: 44px;
    padding: 0 0.7rem;
    color: var(--text);
    font-family: var(--font-display);
    font-size: 1.05rem;
    font-weight: 700;
    line-height: 1;
    cursor: pointer;
    background: rgba(27, 23, 19, 0.72);
    border: 1px solid var(--line-strong);
    border-radius: 999px;
    backdrop-filter: blur(6px);
    transition: background-color 0.2s var(--ease), border-color 0.2s var(--ease), transform 0.2s var(--ease);
}

.hero-nav {
    position: absolute;
    top: 50%;
    z-index: 4;
    width: 3.14rem;
    height: 3.14rem;
    padding: 0 0 0.2rem;
    font-size: 1.9rem;
    transform: translateY(-50%);
}
.hero-prev { left: 0.7rem; }
.hero-next { right: 0.7rem; }
.hero-nav:hover { background: var(--surface-2); border-color: var(--accent-text); }   /* no scale: a button that grows under the pointer makes it flicker */
.hero-dot:hover { background: var(--surface-2); border-color: var(--accent-text); }
.hero-dot.is-active { color: var(--on-accent); background: var(--accent); border-color: var(--accent); }

/* the picture and the title of the shown pick are clickable (they open the details) */
.hero-slide.is-active .hero-poster, .hero-slide.is-active .hero-title { cursor: pointer; }
.hero-poster { transition: transform 0.35s var(--ease), box-shadow 0.35s var(--ease); }
.hero-slide.is-active .hero-poster:hover { transform: translateY(-50%) rotate(1.5deg); box-shadow: 0 34px 80px rgba(8, 5, 3, 0.45); }
.hero-slide.is-active .hero-title:hover { color: var(--accent-soft) !important; }

/* the tiny iframe that holds the banner script takes no room */
[class*="st-key-herojs"], [class*="st-key-scrolljs"] { position: absolute; width: 1px; height: 1px; margin: 0; overflow: hidden; opacity: 0; pointer-events: none; }

[class*="st-key-herobanner"] { padding-bottom: 0; }

.chip {
    display: inline-block;
    padding: 0.3rem 0.8rem;
    font-size: 0.88rem;
    font-weight: 600;
    border: 1px solid var(--line-strong);
    border-radius: 999px;
}

.chip-accent { color: var(--accent-soft); background: var(--accent-dim); border-color: transparent; }
.chip-sky { color: var(--sky); background: var(--sky-dim); border: 1px solid rgba(141, 184, 216, 0.4); }

/* =====================================================================
   10. DETAILS WINDOW (st.dialog)
   ===================================================================== */
div[role="dialog"] {
    background: var(--surface);
    border: 1px solid var(--line-strong);
    border-radius: 20px;
}

.dlg-poster {
    display: block;
    width: 100%;
    aspect-ratio: 2 / 3;
    object-fit: cover;
    background: var(--surface-2);
    border-radius: var(--radius);
    box-shadow: 0 18px 44px rgba(0, 0, 0, 0.5);
}

.dlg-meta {
    margin: 0 0 0.5rem !important;
    color: var(--accent-soft) !important;
    font-size: 0.9rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    white-space: pre;
}

.dlg-chips { display: flex; flex-wrap: wrap; gap: 0.4rem; margin: 0 0 0.9rem; }
.dlg-tagline { margin: 0 0 0.7rem !important; color: var(--muted) !important; font-family: var(--font-display); font-style: italic; font-size: 1.25rem; }
.dlg-rating { margin: 0 0 0.9rem !important; color: var(--gold) !important; font-size: 1.1rem; font-weight: 700; }
.dlg-overview { margin: 0 0 0.4rem !important; font-size: 1.1rem; line-height: 1.7; }
.dlg-facts { display: grid; gap: 0.7rem; margin: 0.8rem 0 1.2rem; padding: 1rem 1.1rem; background: var(--surface-2); border: 1px solid var(--line); border-radius: 14px; }
.dlg-facts div { display: grid; grid-template-columns: 7.5rem 1fr; gap: 0.8rem; align-items: baseline; }
.dlg-facts dt { color: var(--accent-soft); font-size: 0.78rem; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase; }
.dlg-facts dd { margin: 0; color: var(--text); font-family: var(--font-display); font-size: 1.05rem; font-weight: 600; line-height: 1.35; }

.dlg-preload { position: absolute; width: 0; height: 0; overflow: hidden; opacity: 0; pointer-events: none; }
.dlg-title {
    margin: 0 0 0.6rem !important;
    font-family: var(--font-display);
    font-size: 2rem;
    line-height: 1.15;
    overflow-wrap: anywhere;
}

/* previous / next movie row at the top of the window: always one line, also on a phone */
[class*="st-key-dlgnav"] { margin: 0 0 0.8rem; }
[class*="st-key-dlgnav"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap; gap: 0.5rem; }
[class*="st-key-dlgnav"] [data-testid="stColumn"] { min-width: 0; }
[class*="st-key-dlgnav"] .stButton > button { white-space: nowrap; min-width: 0; }
.dlg-position { margin: 0 !important; text-align: center; color: var(--muted) !important; font-size: 0.95rem; font-weight: 600; letter-spacing: 0.08em; white-space: nowrap; }

.dlg-label {
    margin: 1.1rem 0 0.35rem !important;
    color: var(--muted) !important;
    font-size: 0.82rem;
    font-weight: 700;
    letter-spacing: 0.16em;
    text-transform: uppercase;
}

/* =====================================================================
   11. STATES: alerts (empty / error / warning), loading, tabs
   ===================================================================== */
div[data-testid="stAlert"] {
    background: var(--surface);
    border: 1px solid var(--line-strong);
    border-radius: 12px;
}

div[data-testid="stAlert"] p { color: var(--text); }

[data-testid="stSpinner"] { color: var(--muted); }

.stTabs [data-baseweb="tab"] { color: var(--muted); font-weight: 600; }
.stTabs [aria-selected="true"] { color: var(--text) !important; }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--sky); }
.stTabs [aria-selected="true"] { color: var(--sky) !important; }
:focus-visible { outline: 2px solid var(--sky) !important; outline-offset: 2px; }

/* =====================================================================
   13. REFINEMENTS (blue accent, bigger titles, aligned cards, pager, notices)
   ===================================================================== */
p.brand { font-size: 2.9rem !important; }
.brand::first-letter { color: inherit; }
.brand-map { color: var(--accent-text); }
p.entry-brand { font-size: 3.6rem !important; text-align: center; margin: 0 0 1.6rem !important; }
.entry-brand::first-letter { color: inherit; }

div[data-testid="stHeading"] h1 {
    margin: 0 0 0.5rem !important;
    padding: 0.1rem 0 0.5rem !important;
    font-size: clamp(2.8rem, 5vw, 4.2rem) !important;
    line-height: 1.15 !important;
    background: linear-gradient(95deg, #F6EFE3 35%, var(--accent-soft) 100%);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}

.eyebrow { margin-bottom: 0.7rem !important; font-size: 0.92rem; }
[data-testid="stMarkdownContainer"] p.page-lede { margin: 0.4rem 0 1.8rem !important; font-size: 1.55rem; line-height: 1.55; }

h2.rail-title {
    display: block !important;
    margin: 3rem 0 0.3rem !important;
    font-size: 2.1rem !important;
    line-height: 1.2 !important;
}
.rail-caption { display: block; margin: 0.4rem 0 0 !important; font-size: 1.05rem; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { margin: 0.2rem 0 0.8rem; font-size: 1.02rem; }
[data-testid="stWidgetLabel"] p { font-size: 0.95rem; }

/* cards: same height for title, rating and tag so posters and text line up in every row */
.movie-card-title, .rail-card-title {
    display: -webkit-box;
    overflow: hidden;
    min-height: 2.6em;
    margin: 0.9rem 0 0.3rem;
    font-size: 1.12rem;
    line-height: 1.3;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
}
p.frame-rating, p.rail-card-rating { min-height: 1.6rem; margin: 0 0 0.45rem !important; font-size: 1rem !important; }
.mc-noteslot { min-height: 2.2rem; }
p.mc-note {
    padding: 0.2rem 0.75rem;
    color: #FBE9DB !important;
    font-size: 0.88rem;
    font-weight: 700;
    background: rgba(217, 102, 58, 0.4);
    border: 1px solid rgba(240, 179, 142, 0.5);
}
.mc-overlay p { font-size: 1rem; }
.mc-overlay .mc-overlay-hint { font-size: 0.9rem; color: var(--sky-soft) !important; }
.chip { font-size: 0.95rem; }
[class*="st-key-rail_"] { align-items: flex-start; }

/* top bar: chips as tall as the buttons, brand and chip on one line */
.viewer-chip {
    display: flex !important;
    align-items: center;
    justify-content: center;
    gap: 0.55rem;
    height: 3.14rem;
    padding: 0 1.2rem;
    font-size: 1rem;
}
.viewer-chip::before { content: ""; width: 0.64rem; height: 0.64rem; background: var(--sky); border-radius: 50%; }
.viewer-chip.guest {
    color: var(--sky-soft) !important;
    background: var(--sky-dim);
    border: 1px dashed rgba(141, 184, 216, 0.6);
}
[class*="st-key-topbar"] [data-testid="stColumn"] { display: flex; align-items: center; }
[class*="st-key-topbar"] [data-testid="stColumn"] > div { width: 100%; }

[class*="st-key-viewer_chip"] button:disabled {
    opacity: 1;
    color: var(--text) !important;
    font-weight: 600;
    background: var(--surface-2);
    border: 1px solid var(--line-strong);
    border-radius: 999px;
    cursor: default;
}
[class*="st-key-viewer_chip_guest"] button:disabled {
    color: var(--sky-soft) !important;
    background: var(--sky-dim);
    border: 1px dashed rgba(141, 184, 216, 0.6);
}

/* status line and notices on the Recommended page */
.status-line { margin: -0.2rem 0 0.9rem !important; color: var(--muted) !important; font-size: 1.05rem; }
.notice {
    display: flex;
    align-items: center;
    gap: 0.7rem;
    margin: 0.4rem 0 1rem;
    padding: 0.85rem 1.2rem;
    color: var(--text);
    font-size: 1.05rem;
    font-weight: 500;
    background: var(--sky-dim);
    border: 1px solid rgba(141, 184, 216, 0.5);
    border-radius: 12px;
}
.notice::before { content: "\\2191"; color: var(--sky); font-weight: 800; }

/* alerts: dusty blue instead of green */
div[data-testid="stAlert"] { border-left: 4px solid var(--sky); }
div[data-testid="stAlert"] svg { color: var(--sky); fill: var(--sky); }

/* footer pager: centred, readable even when a button is disabled */
[class*="st-key-pager"] { margin: 2.4rem 0 1rem; }
[class*="st-key-pager"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap; gap: 0.5rem; }
[class*="st-key-pager"] [data-testid="stColumn"] { min-width: 0; }
[class*="st-key-pager"] .stButton > button { min-width: 0; white-space: nowrap; }
[class*="st-key-pager"] .stButton > button:disabled {
    color: #CFC4B2 !important;
    opacity: 0.55;
    background: var(--surface);
    border-color: var(--line);
}
.pager-text { margin: 0 !important; text-align: center; font-size: 1.08rem; font-weight: 600; line-height: 3.14rem; white-space: nowrap; }
@media (max-width: 640px) {
    [class*="st-key-pager"] .stButton > button { padding-left: 0.4rem; padding-right: 0.4rem; font-size: 0.85rem; }
    .pager-text { font-size: 0.9rem; }
}

/* sign-in screen: centred */
.entry-title { max-width: 18ch; margin: 0 auto 1rem !important; text-align: center; }
.entry-lede { margin: 0 auto 2rem !important; text-align: center; }
[data-testid="stForm"] { max-width: none; }
.guest-box { margin: 2.2rem auto 0.8rem; max-width: none; }
.stTabs [role="tablist"] { justify-content: center; }

/* =====================================================================
   14. MOVIEMAP ATLAS: logo, titles, section headers, bands, banner
   ===================================================================== */
.brand-map {
    background: linear-gradient(90deg, #E8794A 0%, var(--gold) 100%);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}

div[data-testid="stHeading"] h1 {
    background: linear-gradient(95deg, #F6EFE3 30%, #F0B38E 100%);
    -webkit-background-clip: text;
    background-clip: text;
}

.eyebrow { display: flex; align-items: center; gap: 0.7rem; color: var(--sky) !important; }
.eyebrow::before {
    content: "";
    width: 2.14rem;
    height: 3px;
    border-radius: 2px;
    background: linear-gradient(90deg, #E8794A, var(--gold));
}

/* section headers: a dusty-blue bar on the left and a fading line underneath */
h2.rail-title {
    padding-left: 1rem;
    border-left: 5px solid var(--sky);
    border-radius: 2px;
}
h2.rail-title::after {
    content: "";
    display: block;
    height: 1px;
    margin-top: 0.9rem;
    background: linear-gradient(90deg, var(--line-strong), transparent);
}

/* every carousel / list sits on its own band, so the page reads as separate blocks */
[class*="st-key-banda_"], [class*="st-key-bandb_"] {
    margin: 1.8rem 0;
    padding: 0.2rem 1.6rem 1rem;
    border: 1px solid var(--line);
    border-radius: 22px;
}
[class*="st-key-banda_"] { background: var(--surface); }
[class*="st-key-bandb_"] {
    background: linear-gradient(160deg, rgba(217, 102, 58, 0.16), rgba(141, 184, 216, 0.05) 70%);
}
[class*="st-key-banda_"] h2.rail-title, [class*="st-key-bandb_"] h2.rail-title { margin-top: 1.4rem !important; }

/* match tags: dusty blue, readable but quiet */
p.mc-note {
    color: #C9DEEE !important;
    background: rgba(141, 184, 216, 0.12);
    border: 1px solid rgba(141, 184, 216, 0.45);
}

/* banner: terracotta-to-blue glow over the picture, TMDB backdrops sharp */
.hero-art::before {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(120deg, rgba(217, 102, 58, 0.45), rgba(141, 184, 216, 0.16) 65%, transparent);
}
.hero-bg.hero-backdrop { opacity: 0.95; filter: none; transform: none; }

/* =====================================================================
   12. RESPONSIVE, TOUCH AND MOTION
   ===================================================================== */
@media (max-width: 760px) {
    .block-container { padding: 4.5rem 1rem 3rem; }
    [class*="st-key-herobanner"] { min-height: 24.29rem; border-radius: 18px; }
    .hero-poster { display: none; }
    .hero-copy { max-width: 100%; }
    .hero-controls { right: auto; left: calc(var(--hp) + 1.6rem); bottom: calc(var(--hp) + 3.6rem); }
    .hero-nav { top: 30%; }
    .hero-copy { margin-left: 1.2rem; }
    .hero-shade { background: linear-gradient(0deg, rgba(18, 14, 10, 0.95), rgba(18, 14, 10, 0.55)); }
}

/* no hover on phones and tablets: the info panel is always there, in a compact form */
@media (hover: none) {
    .mc-overlay {
        opacity: 1;
        transform: none;
        padding-top: 1.6rem;
    }
    .mc-overlay .mc-overlay-hint { display: none; }
    [class*="st-key-mcard_"] .mc-poster { transform: none !important; }
    [class*="st-key-mcard_"] .mc-poster img { filter: none !important; }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        scroll-behavior: auto !important;
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
    }
    [class*="st-key-mcard_"]:hover .mc-poster img,
    [class*="st-key-mcard_"]:focus-within .mc-poster img { transform: none; }
    .mc-overlay { transform: none; }
    [class*="st-key-mcard_"]:has([class*="st-key-mopen_"]:hover) .mc-poster { transform: none; }
    /* the banner does not rotate by itself (the script checks this too); the arrows still work */
    .hero-slide { transition: none; }
}
/* =====================================================================
   14. COMPACT HEADER (more of the page visible on entering) and slim details arrows
   ===================================================================== */
@media (min-width: 761px) {
    .block-container { padding-top: 3.6rem; }
}
p.brand { font-size: 2.1rem !important; }
[class*="st-key-topbar"] { margin-bottom: 0.7rem; padding-bottom: 0.5rem; }
[class*="st-key-topbar"] .stButton > button { min-height: 2.57rem; height: 2.57rem; padding: 0 1rem; font-size: 0.92rem; }
.viewer-chip { height: 2.57rem; font-size: 0.92rem; }
h1 { font-size: clamp(1.9rem, 3.4vw, 2.7rem); padding-bottom: 0.3rem; }
.eyebrow { margin-bottom: 0.2rem !important; }

/* details window: the round arrows sit in the top right corner, left of the close button (no room of their own) */
[role="dialog"] { position: relative; }
[class*="st-key-dlgnav"] {
    position: absolute;
    top: 0.7rem;
    right: 3.9rem;
    z-index: 20;
    width: auto !important;
    margin: 0;
    flex-wrap: nowrap;
}
[class*="st-key-dlgnav"] .stButton > button {
    width: 44px; min-width: 44px; height: 44px; min-height: 44px; padding: 0;
    border-radius: 50%; font-size: 1.5rem; line-height: 1;
}
/* the window's own title ("Movie details") is made invisible, but keeps its place, so the header and the close button work as always;
   the movie's title next to the poster is the heading */
[role="dialog"] h2:not(.dlg-title) { visibility: hidden; }

/* =====================================================================
   15. COMPACT SECTION HEADINGS (title and caption on one line, less empty space around the cards)
   ===================================================================== */
h2.rail-title {
    display: flex !important;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 0.1rem 0.9rem;
    margin: 2rem 0 0.2rem !important;
    font-size: 1.6rem !important;
    line-height: 1.15 !important;
}
h2.rail-title::after { flex: 0 0 100%; margin-top: 0.5rem; }
.rail-caption { display: inline !important; margin: 0 !important; font-size: 0.98rem; }
[class*="st-key-banda_"] h2.rail-title, [class*="st-key-bandb_"] h2.rail-title { margin-top: 0.9rem !important; }
[class*="st-key-banda_"], [class*="st-key-bandb_"] { margin: 1.2rem 0; padding: 0.2rem 1.4rem 0.6rem; }
[class*="st-key-rail_"] { padding: 0.9rem 0.6rem 1rem; }

/* the signed-in / guest chip keeps its look (the top bar button rules above only set its size) */
[class*="st-key-topbar"] [class*="st-key-viewer_chip_guest"] button:disabled {
    color: var(--sky-soft) !important;
    background: var(--sky-dim) !important;
    border: 1px dashed rgba(141, 184, 216, 0.6) !important;
    border-radius: 999px;
}
[class*="st-key-topbar"] [class*="st-key-viewer_chip"]:not([class*="st-key-viewer_chip_guest"]) button:disabled {
    color: var(--text) !important;
    background: var(--surface-2) !important;
    border: 1px solid var(--line-strong) !important;
    border-radius: 999px;
}

/* =====================================================================
   16. SIGN-IN SCREEN: easier to read text, signed-in chip, trailer links
   ===================================================================== */
/* tabs: Log in / Create account (both the older and the newer Streamlit tab markup) */
.stTabs [data-baseweb="tab"], .stTabs [data-testid="stTab"] { padding: 0.5rem 1.2rem 0.75rem; }
.stTabs [data-baseweb="tab"] p, .stTabs [data-testid="stTab"] p {
    font-size: 1.3rem !important;
    font-weight: 700 !important;
    line-height: 1.3 !important;
}
.stTabs [aria-selected="true"] p { color: var(--sky) !important; }

/* the form box: labels, fields, hints and the submit button */
[data-testid="stForm"] { padding: 1.7rem 1.8rem 1.6rem; }
[data-testid="stForm"] [data-testid="stWidgetLabel"] p {
    color: var(--text);
    font-size: 1.25rem !important;
    font-weight: 700;
    letter-spacing: 0.01em;
}
[data-testid="stForm"] input {
    min-height: 3rem;
    font-size: 1.3rem !important;
    font-weight: 500;
    color: var(--text) !important;
}
[data-testid="stForm"] [data-baseweb="input"] { min-height: 3rem; border-radius: 10px; }
[data-testid="stForm"] [data-testid="InputInstructions"] { font-size: 0.9rem; color: var(--muted); }
[data-testid="stForm"] [data-testid="stTooltipIcon"] svg { width: 1.1rem; height: 1.1rem; }
[data-testid="stForm"] .stFormSubmitButton button,
[data-testid="stForm"] [data-testid="stBaseButton-primaryFormSubmit"] { min-height: 3rem; padding: 0 1.6rem; }
[data-testid="stForm"] .stFormSubmitButton button p,
[data-testid="stForm"] [data-testid="stBaseButton-primaryFormSubmit"] p { font-size: 1.3rem !important; font-weight: 700; }
[data-testid="stForm"] [data-testid="stAlert"] p { font-size: 1.05rem; }

/* the "Just browsing?" note and its button */
.guest-box { padding: 1.2rem 1.5rem; }
.guest-box p.guest-title { font-size: 1.6rem !important; line-height: 1.2 !important; margin-bottom: 0.4rem !important; }
.guest-box p.guest-text { font-size: 1.2rem !important; line-height: 1.55 !important; color: var(--text) !important; opacity: 0.9; }
[class*="st-key-guest_continue"] .stButton > button { min-height: 3rem; padding: 0 1.5rem; }
[class*="st-key-guest_continue"] .stButton > button p { font-size: 1.3rem !important; font-weight: 700; }

/* the "Signed in as ..." chip: same pill as before, with its small blue dot next to the text (the guest chip keeps its dashed blue look) */
[class*="st-key-topbar"] [class*="st-key-viewer_chip"]:not([class*="st-key-viewer_chip_guest"]) button:disabled p::before {
    content: "";
    display: inline-block;
    width: 0.64rem;
    height: 0.64rem;
    margin-right: 0.55rem;
    vertical-align: 0.04em;
    background: var(--sky);
    border-radius: 50%;
}

/* details window: "Trailer and more" sits right under the poster */
.dlg-label-trailer { margin-top: 1rem !important; }
[role="dialog"] .stLinkButton { width: 100%; }
[role="dialog"] .stLinkButton > a { display: flex; width: 100%; justify-content: center; white-space: nowrap; }

/* =====================================================================
   17. TOP 5 BANNER: space above the "Synopsis and trailer" button, smaller number buttons
   ===================================================================== */
@media (min-width: 761px) {
    /* the chip ("Good match") no longer touches the button below it */
    .hero-slide { padding-bottom: calc(var(--hp) + 4.9rem); }
}
@media (max-width: 760px) {
    .hero-chips { margin-bottom: 0.4rem; }
}
.hero-dot {
    min-width: 36px;
    min-height: 36px;
    height: 36px;
    padding: 0 0.5rem;
    font-size: 0.9rem;
}
.hero-controls { gap: 0.35rem; }

/* =====================================================================
   18. SECTION HEADINGS: a thin divider between the title and its subtitle, subtitle a little quieter
   ===================================================================== */
h2.rail-title { align-items: center; column-gap: 0.2rem; }
h2.rail-title .rail-caption {
    padding-left: 1rem;
    margin-left: 0.6rem !important;
    border-left: 1px solid var(--line-strong);
    color: var(--muted) !important;
    font-size: 0.92rem !important;
    font-weight: 500;
    line-height: 1.25;
}
@media (max-width: 640px) {
    h2.rail-title .rail-caption { padding-left: 0; margin-left: 0 !important; border-left: 0; }
}

/* =====================================================================
   19. NO DIMMING WHILE THE APP RERUNS
   ===================================================================== */
/* While a rerun takes a moment (rating a movie, changing page) Streamlit fades everything that is not drawn
   again yet to a third of its opacity, so the whole page looks blurred and flickers. Keep it as it is. */
[data-stale="true"], [data-testid="stElementContainer"][data-stale="true"],
[data-testid="stMain"] [data-stale="true"] { opacity: 1 !important; transition: none !important; }

/* onboarding progress line */
.stProgress [data-testid="stMarkdownContainer"] p {
    font-family: "Source Sans", "Source Sans Pro", "Source Sans 3", sans-serif !important;
    font-size: 1.3rem !important;
}

/* filter bar and its buttons: one font, one size, faded until hovered */
[class*="st-key-filterbar"] input,
[class*="st-key-filterbar"] input::placeholder,
[class*="st-key-filterbar"] [data-baseweb="select"],
[class*="st-key-filterbar"] [data-baseweb="select"] *,
[class*="st-key-filterbar"] .stButton > button p,
[class*="st-key-onboarding_continue"] .stButton > button p {
    font-family: "Source Sans", "Source Sans Pro", "Source Sans 3", sans-serif !important;
    font-size: 1.1rem !important;
    font-weight: 400 !important;
}
[class*="st-key-filterbar"] input,
[class*="st-key-filterbar"] input::placeholder,
[class*="st-key-filterbar"] [data-baseweb="select"] *,
[class*="st-key-filterbar"] .stButton > button p { color: var(--muted) !important; }

[class*="st-key-filterbar"] [data-baseweb="input"],
[class*="st-key-filterbar"] [data-baseweb="select"] > div,
[class*="st-key-filterbar"] .stButton > button {
    opacity: 0.7;
    transition: opacity 0.3s ease;
}
[class*="st-key-filterbar"] [data-baseweb="input"]:hover,
[class*="st-key-filterbar"] [data-baseweb="input"]:focus-within,
[class*="st-key-filterbar"] [data-baseweb="select"] > div:hover,
[class*="st-key-filterbar"] [data-baseweb="select"] > div:focus-within,
[class*="st-key-filterbar"] .stButton > button:hover { opacity: 1; }

/* fields and buttons the same height, text centred */
[class*="st-key-filterbar"] [data-baseweb="input"],
[class*="st-key-filterbar"] [data-baseweb="select"] > div {
    min-height: 3rem;
    align-items: center;
}
[class*="st-key-filterbar"] .stButton > button,
[class*="st-key-onboarding_continue"] .stButton > button { min-height: 3rem; height: 3rem; }

"""

def apply_global_styles():
    """Inject the app stylesheet (call once at the top of the main script)."""
    st.markdown(f"<style>{GLOBAL_CSS}</style>", unsafe_allow_html=True)
