"""
ui_components.py - Reusable presentation pieces (HTML blocks, chart styling,
sidebar, input area). Contains NO business logic: nothing here calls the LLM,
the database, or the SQL pipeline. Data comes in as arguments.
"""

import html
from typing import Sequence

import pandas as pd
import plotly.express as px
import streamlit as st

from ui_theme import CHART_COLORS


# --------------------------------------------------------------------------- #
# Page chrome
# --------------------------------------------------------------------------- #
def render_masthead() -> None:
    st.markdown(
        '<div class="masthead">'
        "<h1>Ask your retail data</h1>"
        "<p>Type a question about revenue, margin or stock in plain English. "
        "You get an answer, a chart and the exact SQL behind it.</p>"
        "</div>",
        unsafe_allow_html=True,
    )


def render_sidebar(models: Sequence[str], schema_text: str) -> str:
    """Draw the sidebar and return the selected model name."""
    with st.sidebar:
        st.subheader("Settings")
        selected_model = st.selectbox("Language model (Groq)", list(models), index=0)
        st.markdown(
            '<p class="side-note">The larger model is usually more accurate. '
            "The smaller one answers faster.</p>",
            unsafe_allow_html=True,
        )
        st.divider()
        st.subheader("Data available")
        st.markdown(
            '<p class="side-note">Products, channels, orders and inventory '
            "for a beauty and personal-care brand portfolio.</p>",
            unsafe_allow_html=True,
        )
        with st.expander("View database schema"):
            st.code(schema_text, language="sql")
    return selected_model


# --------------------------------------------------------------------------- #
# Input area
# --------------------------------------------------------------------------- #
def _set_question(text: str) -> None:
    st.session_state["question_input"] = text


def render_question_input(sample_questions: Sequence[str]) -> tuple[str, bool]:
    """Draw the question box, run button and example chips.

    Returns (question_text, run_clicked). Uses the same session-state key
    ("question_input") as the original app.
    """
    if "question_input" not in st.session_state:
        st.session_state["question_input"] = sample_questions[0]

    question = st.text_input(
        "Your question",
        key="question_input",
        placeholder="e.g. Which brand has the best gross margin?",
    )
    run_clicked = st.button("Run analysis", type="primary")

    st.caption("Or start from an example:")
    st.markdown('<div class="chip-row">', unsafe_allow_html=True)
    cols = st.columns(2)
    for idx, sample in enumerate(sample_questions):
        cols[idx % 2].button(
            sample,
            key=f"sample_{idx}",
            on_click=_set_question,
            args=(sample,),
            use_container_width=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)
    return question, run_clicked


# --------------------------------------------------------------------------- #
# Result blocks
# --------------------------------------------------------------------------- #
def render_answer(summary: str, empty: bool = False) -> None:
    safe = html.escape(summary).replace("\n", "<br>")
    label = "No matching data" if empty else "The short answer"
    cls = "answer empty" if empty else "answer"
    st.markdown(
        f'<div class="{cls}"><div class="answer-label">{label}</div>'
        f'<div class="answer-text">{safe}</div></div>',
        unsafe_allow_html=True,
    )


def render_facts(rows: int, latency_ms: float, attempts: int) -> None:
    if attempts > 1:
        attempt_html = (
            '<span class="fact warn"><span class="k">SQL attempts</span>'
            f'<span class="v">{attempts} (self-corrected)</span></span>'
        )
    else:
        attempt_html = (
            '<span class="fact good"><span class="k">SQL attempts</span>'
            '<span class="v">1 (first pass)</span></span>'
        )
    st.markdown(
        '<div class="facts">'
        f'<span class="fact"><span class="k">Rows returned</span><span class="v">{rows}</span></span>'
        f'<span class="fact"><span class="k">Execution time</span><span class="v">{latency_ms} ms</span></span>'
        f"{attempt_html}"
        "</div>",
        unsafe_allow_html=True,
    )


def render_problem(title: str, detail: str) -> None:
    st.markdown(
        f'<div class="problem"><div class="title">{html.escape(title)}</div>'
        f'<div class="detail">{html.escape(detail)}</div></div>',
        unsafe_allow_html=True,
    )


def render_styled_chart(df: pd.DataFrame) -> bool:
    """Same chart rules as app.render_auto_chart, restyled. Returns True if drawn."""
    if df.empty or len(df) < 2 or len(df) > 40 or len(df.columns) < 2:
        return False

    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    non_numeric_cols = [c for c in df.columns if c not in numeric_cols]
    if not numeric_cols or not non_numeric_cols:
        return False

    x_col, y_col = non_numeric_cols[0], numeric_cols[0]
    pretty_y = y_col.replace("_", " ").title()
    pretty_x = x_col.replace("_", " ").title()

    if "date" in x_col.lower() or "month" in x_col.lower():
        fig = px.line(df, x=x_col, y=y_col, markers=True, color_discrete_sequence=CHART_COLORS)
    else:
        fig = px.bar(df, x=x_col, y=y_col, text_auto=".2s", color_discrete_sequence=CHART_COLORS)
        fig.update_traces(marker_line_width=0, textposition="outside", cliponaxis=False)

    fig.update_layout(
        title=dict(text=f"{pretty_y} by {pretty_x}", x=0, font=dict(size=16)),
        margin=dict(l=8, r=8, t=56, b=8),
        xaxis_title=None,
        yaxis_title=pretty_y,
        bargap=0.35,
        font=dict(family="DM Sans, sans-serif"),
    )
    fig.update_yaxes(gridcolor="rgba(128,128,140,0.2)", zeroline=False)
    fig.update_xaxes(showgrid=False)
    st.plotly_chart(fig, use_container_width=True)
    return True


def render_results_tabs(df: pd.DataFrame, sql: str) -> None:
    """Chart / Data / SQL tabs for a successful query."""
    tab_chart, tab_data, tab_sql = st.tabs(["Chart", "Data", "SQL used"])

    with tab_chart:
        if not render_styled_chart(df):
            st.caption("This result doesn't suit a chart. Open the Data tab to see the table.")

    with tab_data:
        st.dataframe(df, use_container_width=True, hide_index=True)

    with tab_sql:
        st.caption("This is the exact read-only query that produced the answer above.")
        st.code(sql, language="sql")


def render_failure(attempts: int, error: str, sql: str) -> None:
    render_problem(f"The query could not be completed after {attempts} attempt(s)", error)
    st.caption("Try rephrasing the question, or check the SQL the model wrote:")
    with st.expander("Failed SQL query"):
        st.code(sql, language="sql")
