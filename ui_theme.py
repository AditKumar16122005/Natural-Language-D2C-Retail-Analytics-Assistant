"""
ui_theme.py - Design tokens and CSS only. No Streamlit pages, no business logic.

Change colors, fonts and spacing here to restyle the whole app.
"""

import streamlit as st

# --------------------------------------------------------------------------- #
# Design tokens
# --------------------------------------------------------------------------- #
BERRY = "#B3295E"      # primary accent (actions, key figures)
LAGOON = "#1E8C8C"     # secondary accent (healthy / positive states)
SAFFRON = "#D9962B"    # attention (retries, warnings)
DANGER = "#C0392B"     # errors

CHART_COLORS = [BERRY, LAGOON, SAFFRON, "#6C4AB6", "#3E7CB1", "#8A8F98"]

FONT_DISPLAY = "'Fraunces', Georgia, serif"
FONT_BODY = "'DM Sans', system-ui, -apple-system, 'Segoe UI', sans-serif"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=DM+Sans:wght@400;500;600&display=swap');

:root {{
    --berry: {BERRY};
    --lagoon: {LAGOON};
    --saffron: {SAFFRON};
    --danger: {DANGER};
    --surface: rgba(128, 128, 140, 0.08);
    --surface-strong: rgba(128, 128, 140, 0.14);
    --line: rgba(128, 128, 140, 0.28);
    --muted: rgba(128, 128, 140, 0.95);
}}

html, body, [class*="css"], .stApp, button, input, textarea {{
    font-family: {FONT_BODY};
}}

/* Layout ------------------------------------------------------------------ */
.block-container {{
    padding-top: 2.2rem;
    padding-bottom: 4rem;
    max-width: 1180px;
}}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}

/* Masthead ---------------------------------------------------------------- */
.masthead h1 {{
    font-family: {FONT_DISPLAY};
    font-weight: 600;
    font-size: clamp(2rem, 4.2vw, 3rem);
    letter-spacing: -0.02em;
    line-height: 1.1;
    margin: 0 0 0.5rem 0;
    padding: 0;
}}
.masthead p {{
    font-size: 1.05rem;
    color: var(--muted);
    max-width: 62ch;
    margin: 0 0 1.6rem 0;
}}

/* Prompt chips (sample questions) ----------------------------------------- */
.chip-row .stButton > button {{
    border-radius: 999px;
    font-size: 0.82rem;
    padding: 0.35rem 0.9rem;
    border: 1px solid var(--line);
    background: transparent;
    min-height: 0;
    height: auto;
    text-align: left;
    white-space: normal;
    line-height: 1.3;
    transition: border-color .15s ease, background .15s ease;
}}
.chip-row .stButton > button:hover {{
    border-color: var(--berry);
    background: var(--surface);
    color: inherit;
}}

/* Question input ---------------------------------------------------------- */
div[data-testid="stTextInput"] input {{
    font-size: 1.05rem;
    padding: 0.85rem 1rem;
    border-radius: 12px;
    border: 1.5px solid var(--line);
}}
div[data-testid="stTextInput"] input:focus {{
    border-color: var(--berry);
    box-shadow: 0 0 0 3px rgba(179, 41, 94, 0.18);
}}
div[data-testid="stTextInput"] label p {{
    font-weight: 600;
    font-size: 0.95rem;
}}

/* Primary button ---------------------------------------------------------- */
.stButton > button[kind="primary"] {{
    background: var(--berry);
    border: 1px solid var(--berry);
    color: #fff;
    border-radius: 12px;
    padding: 0.6rem 1.6rem;
    font-weight: 600;
    transition: filter .15s ease, transform .1s ease;
}}
.stButton > button[kind="primary"]:hover {{
    filter: brightness(1.08);
    border-color: var(--berry);
    color: #fff;
}}
.stButton > button[kind="primary"]:active {{ transform: translateY(1px); }}
.stButton > button:focus-visible {{
    outline: 3px solid rgba(179, 41, 94, 0.45);
    outline-offset: 2px;
}}

/* Answer: the one memorable element --------------------------------------- */
.answer {{
    border-left: 5px solid var(--berry);
    background: var(--surface);
    border-radius: 4px 16px 16px 4px;
    padding: 1.4rem 1.7rem;
    margin: 1.6rem 0 1.2rem 0;
}}
.answer .answer-label {{
    font-size: 0.85rem;
    font-weight: 600;
    color: var(--berry);
    margin-bottom: 0.5rem;
}}
.answer .answer-text {{
    font-family: {FONT_DISPLAY};
    font-weight: 500;
    font-size: clamp(1.15rem, 2vw, 1.5rem);
    line-height: 1.5;
    letter-spacing: -0.005em;
}}
.answer.empty {{ border-left-color: var(--saffron); }}
.answer.empty .answer-label {{ color: var(--saffron); }}

/* Run facts --------------------------------------------------------------- */
.facts {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.6rem;
    margin-bottom: 1.4rem;
}}
.fact {{
    display: inline-flex;
    align-items: baseline;
    gap: 0.5rem;
    padding: 0.45rem 0.9rem;
    border: 1px solid var(--line);
    border-radius: 999px;
    font-size: 0.9rem;
}}
.fact .k {{ color: var(--muted); }}
.fact .v {{ font-weight: 600; }}
.fact.good {{ border-color: var(--lagoon); }}
.fact.good .v {{ color: var(--lagoon); }}
.fact.warn {{ border-color: var(--saffron); }}
.fact.warn .v {{ color: var(--saffron); }}

/* Error panel ------------------------------------------------------------- */
.problem {{
    border-left: 5px solid var(--danger);
    background: rgba(192, 57, 43, 0.09);
    border-radius: 4px 16px 16px 4px;
    padding: 1.1rem 1.4rem;
    margin: 1.4rem 0 0.8rem 0;
}}
.problem .title {{ font-weight: 600; margin-bottom: 0.3rem; }}
.problem .detail {{ color: var(--muted); font-size: 0.92rem; word-break: break-word; }}

/* Tabs -------------------------------------------------------------------- */
button[data-baseweb="tab"] {{ font-weight: 600; }}
div[data-baseweb="tab-highlight"] {{ background-color: var(--berry) !important; }}

/* Sidebar ----------------------------------------------------------------- */
section[data-testid="stSidebar"] {{ border-right: 1px solid var(--line); }}
section[data-testid="stSidebar"] h3 {{
    font-family: {FONT_DISPLAY};
    font-weight: 600;
    font-size: 1.15rem;
}}
.side-note {{ color: var(--muted); font-size: 0.85rem; line-height: 1.45; }}

/* Section headings -------------------------------------------------------- */
.stApp h2, .stApp h3 {{
    font-family: {FONT_DISPLAY};
    letter-spacing: -0.01em;
}}

@media (prefers-reduced-motion: reduce) {{
    * {{ transition: none !important; animation: none !important; }}
}}
</style>
"""


def inject_theme() -> None:
    """Apply the global stylesheet. Call once, right after st.set_page_config()."""
    st.markdown(CSS, unsafe_allow_html=True)
