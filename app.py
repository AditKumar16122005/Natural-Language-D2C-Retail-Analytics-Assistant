import os
import time
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

from pathlib import Path

from mcp_server import (
    DB_PATH,
    clean_sql,
    execute_readonly_query,
    get_database_schema,
)
from seed_db import seed_database

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
DEFAULT_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def get_groq_client() -> Groq:
    if not GROQ_API_KEY:
        st.error("Missing GROQ_API_KEY in environment variables or .env file.")
        st.stop()
    return Groq(api_key=GROQ_API_KEY)


def build_sql_prompt(schema: str) -> str:
    return f"""You are a senior analytics engineer writing SQLite queries for a D2C beauty and personal-care company.
Given the database schema below, write a single valid SQLite SELECT query that answers the user's question.

Rules:
1. Output ONLY raw SQL. No markdown fences, no explanations, no comments.
2. Use ONLY tables and columns present in the schema.
3. Gross profit is calculated as (orders.net_revenue - (products.cogs * orders.units_sold)).
4. Gross margin % is ROUND((SUM(orders.net_revenue - products.cogs * orders.units_sold) / NULLIF(SUM(orders.net_revenue), 0)) * 100, 2).
5. Always give computed columns clear, readable aliases (e.g., total_net_revenue, gross_margin_pct).
6. Round floating-point metrics to 2 decimal places.

Database Schema:
{schema}
"""


def generate_sql_with_retry(
    client: Groq, question: str, schema: str, model: str, max_retries: int = 2
) -> dict:
    """Generate SQL, execute against read-only SQLite, and self-correct on errors."""
    system_prompt = build_sql_prompt(schema)
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]

    attempts = 0
    last_sql = ""
    start_time = time.perf_counter()

    while attempts <= max_retries:
        attempts += 1
        completion = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0,
        )
        raw_sql = completion.choices[0].message.content or ""
        last_sql = clean_sql(raw_sql)

        try:
            columns, rows = execute_readonly_query(last_sql, DB_PATH)
            latency_ms = round((time.perf_counter() - start_time) * 1000, 1)
            df = pd.DataFrame(rows, columns=columns)
            return {
                "success": True,
                "sql": last_sql,
                "df": df,
                "attempts": attempts,
                "latency_ms": latency_ms,
                "error": None,
            }
        except Exception as exc:
            error_msg = str(exc)
            if attempts > max_retries:
                latency_ms = round((time.perf_counter() - start_time) * 1000, 1)
                return {
                    "success": False,
                    "sql": last_sql,
                    "df": pd.DataFrame(),
                    "attempts": attempts,
                    "latency_ms": latency_ms,
                    "error": error_msg,
                }
            messages.append({"role": "assistant", "content": last_sql})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"The SQL query failed with error: {error_msg}\n"
                        "Fix the SQL query and return ONLY the corrected SQLite SELECT statement."
                    ),
                }
            )


def summarize_results(client: Groq, question: str, df: pd.DataFrame, model: str) -> str:
    """Generate a concise 2-sentence business takeaway grounded in the query output."""
    if df.empty:
        return "No matching records were found in the database for this query."

    preview = df.head(15).to_markdown(index=False)
    prompt = (
        "You are a business data analyst. Based strictly on the SQL result table below, "
        "write a clear 2-sentence executive summary answering the user's question. "
        "Cite exact numbers from the table and do not invent figures.\n\n"
        f"Question: {question}\n\nResult Table:\n{preview}"
    )
    completion = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
    )
    return (completion.choices[0].message.content or "").strip()


def render_auto_chart(df: pd.DataFrame) -> None:
    """Automatically plot a bar or line chart when the result shape is visualizable."""
    if df.empty or len(df) < 2 or len(df) > 40 or len(df.columns) < 2:
        return

    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    non_numeric_cols = [c for c in df.columns if c not in numeric_cols]

    if not numeric_cols or not non_numeric_cols:
        return

    x_col = non_numeric_cols[0]
    y_col = numeric_cols[0]

    if "date" in x_col.lower() or "month" in x_col.lower():
        fig = px.line(df, x=x_col, y=y_col, markers=True, title=f"{y_col} by {x_col}")
    else:
        fig = px.bar(df, x=x_col, y=y_col, text_auto=".2s", title=f"{y_col} by {x_col}")

    st.plotly_chart(fig, use_container_width=True)


def main() -> None:
    st.set_page_config(
        page_title="Ask Your Retail Data",
        page_icon="📊",
        layout="wide",
    )
    if not os.path.exists(DB_PATH):
        seed_database(DB_PATH)

    st.title("Ask Your Retail Data")
    st.caption(
        "Instant revenue, margin, and stock insights without writing a single line of SQL."
    )

    schema_text = get_database_schema(DB_PATH)

    sample_questions = [
        "Compare total net revenue and gross margin % across brands.",
        "Which sales channels drive the highest net revenue and average discount?",
        "Show top 5 SKUs by total units sold on Quick Commerce channels.",
        "List all SKUs and warehouses where stock on hand is below reorder level.",
        "What is the monthly net revenue trend across regions?",
    ]

    if "question_input" not in st.session_state:
        st.session_state["question_input"] = sample_questions[0]

    with st.sidebar:
        st.subheader("Configuration")
        selected_model = st.selectbox(
            "Groq LLM Model",
            ["openai/gpt-oss-120b", "openai/gpt-oss-20b"],
            index=0,
        )
        st.divider()
        st.subheader("Sample Business Questions")
        for idx, sample in enumerate(sample_questions):
            if st.button(sample, key=f"sample_{idx}", use_container_width=True):
                st.session_state["question_input"] = sample

        st.divider()
        with st.expander("Database Schema (4 Tables)"):
            st.code(schema_text, language="sql")

    question = st.text_input("Ask a business question:", key="question_input")
    run_clicked = st.button("Run Analysis", type="primary")

    if run_clicked and question.strip():
        client = get_groq_client()
        with st.spinner("Generating & validating SQL query..."):
            result = generate_sql_with_retry(client, question, schema_text, selected_model)

        if not result["success"]:
            st.error(f"Query failed after {result['attempts']} attempt(s): {result['error']}")
            with st.expander("Failed SQL Query"):
                st.code(result["sql"], language="sql")
        else:
            df = result["df"]
            summary = summarize_results(client, question, df, selected_model)

            st.subheader("Executive Answer")
            st.info(summary)

            col1, col2, col3 = st.columns(3)
            col1.metric("Rows Returned", len(df))
            col2.metric("Execution Latency", f"{result['latency_ms']} ms")
            col3.metric(
                "SQL Attempts",
                f"{result['attempts']} (Self-Corrected)" if result["attempts"] > 1 else "1 (First Pass)",
            )

            render_auto_chart(df)

            st.subheader("Retrieved Data")
            st.dataframe(df, use_container_width=True, hide_index=True)

            with st.expander("Cited SQL Query & Verification"):
                st.code(result["sql"], language="sql")


if __name__ == "__main__":
    main()