"""
app_ui.py - Entry point for the redesigned UI.

This file only wires things together:
    ui_theme.py       -> colors, fonts, CSS
    ui_components.py  -> visual building blocks (no logic)
    app.py            -> the ORIGINAL business logic (unchanged)

Run:  streamlit run app_ui.py
"""

import os

import streamlit as st

# Original logic, imported as-is
from app import generate_sql_with_retry, get_groq_client, summarize_results
from mcp_server import DB_PATH, get_database_schema
from seed_db import seed_database

# New presentation layer
from ui_components import (
    render_answer,
    render_facts,
    render_failure,
    render_masthead,
    render_question_input,
    render_results_tabs,
    render_sidebar,
)
from ui_theme import inject_theme

MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]

SAMPLE_QUESTIONS = [
    "Compare total net revenue and gross margin % across brands.",
    "Which sales channels drive the highest net revenue and average discount?",
    "Show top 5 SKUs by total units sold on Quick Commerce channels.",
    "List all SKUs and warehouses where stock on hand is below reorder level.",
    "What is the monthly net revenue trend across regions?",
]


def main() -> None:
    st.set_page_config(
        page_title="Ask Your Retail Data",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_theme()

    if not os.path.exists(DB_PATH):
        seed_database(DB_PATH)
    schema_text = get_database_schema(DB_PATH)

    selected_model = render_sidebar(MODELS, schema_text)
    render_masthead()
    question, run_clicked = render_question_input(SAMPLE_QUESTIONS)

    if not (run_clicked and question.strip()):
        return

    client = get_groq_client()
    with st.spinner("Writing and checking the SQL..."):
        result = generate_sql_with_retry(client, question, schema_text, selected_model)

    if not result["success"]:
        render_failure(result["attempts"], result["error"], result["sql"])
        return

    df = result["df"]
    with st.spinner("Summarising the results..."):
        summary = summarize_results(client, question, df, selected_model)

    render_answer(summary, empty=df.empty)
    render_facts(len(df), result["latency_ms"], result["attempts"])
    render_results_tabs(df, result["sql"])


if __name__ == "__main__":
    main()
