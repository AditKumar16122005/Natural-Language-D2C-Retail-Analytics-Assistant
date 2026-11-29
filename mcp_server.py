import json
import re
import sqlite3
from typing import Any
from mcp.server.mcpserver import MCPServer

DB_PATH = "retail_analytics.db"
mcp = MCPServer("Business Data MCP")

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|PRAGMA|VACUUM)\b",
    re.IGNORECASE,
)


def clean_sql(raw_sql: str) -> str:
    """Strip markdown code fences and trailing whitespace/semicolons."""
    cleaned = raw_sql.strip()
    cleaned = re.sub(r"^```(?:sql)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip().rstrip(";").strip()


def validate_readonly_sql(sql: str) -> tuple[bool, str]:
    """Ensure the query is a single read-only SELECT or WITH statement."""
    if not sql:
        return False, "Empty SQL query generated."

    if ";" in sql:
        return False, "Multiple SQL statements are not permitted."

    upper_sql = sql.lstrip().upper()
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        return False, "Only SELECT or WITH (CTE) read-only queries are allowed."

    match = FORBIDDEN_KEYWORDS.search(sql)
    if match:
        return False, f"Forbidden SQL keyword detected: {match.group(1).upper()}"

    return True, "OK"


@mcp.tool()
def get_database_schema(db_path: str = DB_PATH) -> str:
    """Return DDL schemas and sample rows for all tables in the retail database."""
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT name, sql FROM sqlite_master
        WHERE type='table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name;
        """
    )
    tables = cur.fetchall()

    schema_parts = []
    for table_name, ddl in tables:
        cur.execute(f"SELECT * FROM {table_name} LIMIT 2;")
        sample_rows = cur.fetchall()
        col_names = [desc[0] for desc in cur.description]
        schema_parts.append(
            f"{ddl};\n-- Sample columns: {col_names}\n-- Sample rows: {sample_rows}"
        )

    conn.close()
    return "\n\n".join(schema_parts)


def execute_readonly_query(
    sql: str, db_path: str = DB_PATH, max_rows: int = 200
) -> tuple[list[str], list[tuple[Any, ...]]]:
    """Validate and execute a read-only SQL query against SQLite."""
    cleaned = clean_sql(sql)
    is_valid, reason = validate_readonly_sql(cleaned)
    if not is_valid:
        raise ValueError(f"SQL Guardrail Blocked Execution: {reason}")

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        cur = conn.cursor()
        cur.execute(cleaned)
        columns = [desc[0] for desc in cur.description] if cur.description else []
        rows = cur.fetchmany(max_rows)
        return columns, rows
    finally:
        conn.close()


@mcp.tool()
def run_readonly_sql(query: str) -> str:
    """Execute a validated read-only SQL query and return JSON records."""
    try:
        columns, rows = execute_readonly_query(query)
        records = [dict(zip(columns, row)) for row in rows]
        return json.dumps({"row_count": len(records), "data": records}, indent=2)
    except Exception as exc:
        return json.dumps({"error": str(exc)})


if __name__ == "__main__":
    mcp.run()