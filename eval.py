import json
import os
import time
from dotenv import load_dotenv
from groq import Groq

from app import generate_sql_with_retry
from mcp_server import DB_PATH, execute_readonly_query, get_database_schema
from seed_db import seed_database

load_dotenv()

BENCHMARK_CASES = [
    {
        "question": "What is the total net revenue across all orders?",
        "ground_truth_sql": "SELECT ROUND(SUM(net_revenue), 2) FROM orders",
    },
    {
        "question": "Show total net revenue by brand ordered from highest to lowest.",
        "ground_truth_sql": """
            SELECT p.brand, ROUND(SUM(o.net_revenue), 2) AS total_net_revenue
            FROM orders o
            JOIN products p ON o.sku_id = p.sku_id
            GROUP BY p.brand
            ORDER BY total_net_revenue DESC
        """,
    },
    {
        "question": "Which sales channel generated the highest total units sold?",
        "ground_truth_sql": """
            SELECT c.channel_name, SUM(o.units_sold) AS total_units
            FROM orders o
            JOIN channels c ON o.channel_id = c.channel_id
            GROUP BY c.channel_name
            ORDER BY total_units DESC
            LIMIT 1
        """,
    },
    {
        "question": "Calculate total net revenue for Quick Commerce channels only.",
        "ground_truth_sql": """
            SELECT ROUND(SUM(o.net_revenue), 2)
            FROM orders o
            JOIN channels c ON o.channel_id = c.channel_id
            WHERE c.channel_type = 'Quick Commerce'
        """,
    },
    {
        "question": "List each product category and its total gross profit.",
        "ground_truth_sql": """
            SELECT p.category, ROUND(SUM(o.net_revenue - (p.cogs * o.units_sold)), 2) AS gross_profit
            FROM orders o
            JOIN products p ON o.sku_id = p.sku_id
            GROUP BY p.category
            ORDER BY gross_profit DESC
        """,
    },
    {
        "question": "How many SKU-warehouse pairs currently have stock_on_hand below reorder_level?",
        "ground_truth_sql": "SELECT COUNT(*) FROM inventory WHERE stock_on_hand < reorder_level",
    },
    {
        "question": "Which warehouse city holds the highest total stock on hand?",
        "ground_truth_sql": """
            SELECT warehouse_city, SUM(stock_on_hand) AS total_stock
            FROM inventory
            GROUP BY warehouse_city
            ORDER BY total_stock DESC
            LIMIT 1
        """,
    },
    {
        "question": "Show total discount amount given per region.",
        "ground_truth_sql": """
            SELECT region, ROUND(SUM(discount_amount), 2) AS total_discount
            FROM orders
            GROUP BY region
            ORDER BY total_discount DESC
        """,
    },
    {
        "question": "What are the top 3 SKUs by net revenue?",
        "ground_truth_sql": """
            SELECT p.sku_name, ROUND(SUM(o.net_revenue), 2) AS revenue
            FROM orders o
            JOIN products p ON o.sku_id = p.sku_id
            GROUP BY p.sku_name
            ORDER BY revenue DESC
            LIMIT 3
        """,
    },
    {
        "question": "Find total units sold of Sunscreen products in the North region.",
        "ground_truth_sql": """
            SELECT SUM(o.units_sold)
            FROM orders o
            JOIN products p ON o.sku_id = p.sku_id
            WHERE p.category = 'Sunscreen' AND o.region = 'North'
        """,
    },
]


def normalize_rows(rows: list[tuple]) -> list[tuple]:
    """Normalize numeric precision and string casing for column-alias-independent comparison."""
    normalized = []
    for row in rows:
        norm_row = []
        for val in row:
            if isinstance(val, float):
                norm_row.append(round(val, 1))
            elif isinstance(val, str):
                norm_row.append(val.strip().lower())
            else:
                norm_row.append(val)
        normalized.append(tuple(norm_row))
    return sorted(normalized, key=lambda r: str(r))


def run_benchmark() -> None:
    if not os.path.exists(DB_PATH):
        seed_database(DB_PATH)

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("Set GROQ_API_KEY in your .env file before running eval.py")

    client = Groq(api_key=api_key)
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    schema = get_database_schema(DB_PATH)

    total = len(BENCHMARK_CASES)
    first_pass_exec = 0
    final_exec = 0
    exact_result_match = 0
    latencies = []
    detailed_logs = []

    for idx, case in enumerate(BENCHMARK_CASES, start=1):
        q = case["question"]
        _, gt_rows = execute_readonly_query(case["ground_truth_sql"], DB_PATH)

        res = generate_sql_with_retry(client, q, schema, model=model, max_retries=2)
        latencies.append(res["latency_ms"])

        matched = False
        if res["success"]:
            final_exec += 1
            if res["attempts"] == 1:
                first_pass_exec += 1
            pred_rows = [tuple(x) for x in res["df"].to_numpy().tolist()]
            if normalize_rows(pred_rows) == normalize_rows(gt_rows):
                exact_result_match += 1
                matched = True

        status = "PASS" if matched else ("EXEC_ONLY" if res["success"] else "FAIL")
        print(f"[{idx:02d}/{total:02d}] {status} | {res['latency_ms']}ms | {q}")
        detailed_logs.append(
            {
                "question": q,
                "status": status,
                "attempts": res["attempts"],
                "latency_ms": res["latency_ms"],
                "generated_sql": res["sql"],
            }
        )
        time.sleep(0.4)

    metrics = {
        "model": model,
        "total_cases": total,
        "first_pass_execution_rate_pct": round((first_pass_exec / total) * 100, 1),
        "post_retry_execution_rate_pct": round((final_exec / total) * 100, 1),
        "exact_answer_accuracy_pct": round((exact_result_match / total) * 100, 1),
        "avg_latency_ms": round(sum(latencies) / total, 1),
        "results": detailed_logs,
    }

    with open("eval_results.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print("\n--- Benchmark Summary ---")
    print(f"First-Pass SQL Execution : {metrics['first_pass_execution_rate_pct']}%")
    print(f"Post-Retry SQL Execution : {metrics['post_retry_execution_rate_pct']}%")
    print(f"Exact Answer Match       : {metrics['exact_answer_accuracy_pct']}%")
    print(f"Average Latency          : {metrics['avg_latency_ms']} ms")


if __name__ == "__main__":
    run_benchmark()