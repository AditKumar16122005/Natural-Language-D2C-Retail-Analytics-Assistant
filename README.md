# Ask Your Retail Data — Natural-Language Analytics & MCP SQL Assistant

An end-to-end Text-to-SQL analytics application and **Model Context Protocol (MCP)** server that lets business teams query D2C retail revenue, gross margins, channel performance, and warehouse inventory in plain English—without writing SQL.

Built with **Python**, **Streamlit**, **Groq LLM inference**, **SQLite**, **Plotly**, and **MCP**, the system combines schema-aware SQL generation, a self-correcting retry loop, defense-in-depth read-only guardrails, automated charting, and a reproducible evaluation harness.

---

## Key Features

- **Natural-Language to SQL with Self-Correction (`app.py`)**: Translates plain-English business questions into SQLite queries using Groq-hosted LLMs (`openai/gpt-oss-120b` and `openai/gpt-oss-20b`), injecting live DDL schemas, sample rows, and domain-specific financial formulas (Gross Profit and Gross Margin %). Failed queries automatically feed execution errors back to the model for up to 2 self-correction retries.
- **Model Context Protocol (MCP) Server (`mcp_server.py`)**: Exposes `get_database_schema` and `run_readonly_sql` as reusable MCP tools so external AI agents and IDE clients can safely inspect and query the retail database.
- **Defense-in-Depth SQL Guardrails (`mcp_server.py`)**:
  - Strips markdown fences and blocks multi-statement SQL injection (`;`).
  - Enforces strict `SELECT` or `WITH` (CTE) statement prefixes.
  - Rejects destructive/administrative keywords (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `REPLACE`, `TRUNCATE`, `ATTACH`, `DETACH`, `PRAGMA`, `VACUUM`).
  - Connects to SQLite in strict read-only URI mode (`?mode=ro`) and caps output at 200 rows.
- **Grounded Executive Summaries & Auto-Visualization**: Generates concise 2-sentence executive takeaways strictly grounded in returned query results, paired with automatic Plotly bar/line charts (for 2–40 row datasets) and full SQL transparency.
- **Decoupled Presentation Layer (`app_ui.py`, `ui_components.py`, `ui_theme.py`)**: Separates custom theming, accessible CSS tokens, and modular UI components (answer cards, latency/retry badges, and Chart / Data / SQL tabs) from core business logic.
- **Automated Evaluation Benchmark (`eval.py`)**: Evaluates first-pass SQL execution, post-retry execution, alias-independent exact row match accuracy, and average latency against 10 ground-truth analytical queries.

---

## Architecture Overview

```text
User Question (Plain English)
        │
        ▼
┌───────────────────────────┐      ┌──────────────────────────────────┐
│  Streamlit Presentation   │      │         MCP Server Layer         │
│  app_ui.py / ui_theme.py  │      │          mcp_server.py           │
│     ui_components.py      │      │  • get_database_schema()         │
└─────────────┬─────────────┘      │  • run_readonly_sql()            │
              │                    │  • Regex + Read-Only URI Guards  │
              ▼                    └────────────────┬─────────────────┘
┌───────────────────────────┐                       │
│  Core Analytics Engine    │◄──────────────────────┘
│          app.py           │
│  1. Schema + KPI Prompt   │──────► Groq API (gpt-oss-120b / 20b)
│  2. Self-Correcting Loop  │◄────── SQLite (?mode=ro) Execution
│  3. Grounded Summarizer   │
└─────────────┬─────────────┘
              │
              ▼
   Executive Summary + Metrics + Auto Plotly Chart + Cited SQL
```

---

## Retail Database Schema (`seed_db.py`)

Running `seed_db.py` (or launching the app) deterministically seeds `retail_analytics.db` (`random.seed(42)`) simulating a multi-brand Indian D2C beauty & personal-care portfolio across 4 normalized tables:

| Table | Records | Description |
| :--- | :---: | :--- |
| `products` | 12 | SKUs across 5 brands (*Mamaearth, The Derma Co, Aqualogica, Dr. Sheth's, BBlunt*), categories, MRP, and COGS |
| `channels` | 6 | Sales channels across 4 types (*D2C, Quick Commerce [Blinkit, Zepto], Marketplace [Amazon India, Nykaa], Offline Retail*) |
| `orders` | 1,500 | 90 days of transactional orders across 4 regions (*North, West, South, East*) with channel-specific discount bands |
| `inventory` | 48 | Stock-on-hand and reorder thresholds across 4 warehouse cities (*Delhi NCR, Mumbai, Bengaluru, Kolkata*) with ~22% low-stock alerts |

---

## Evaluation Benchmark Results (`eval.py`)

Evaluated across 10 multi-table business queries covering revenue aggregations, gross profit calculations, Quick Commerce filtering, low-stock alerts, and Top-N rankings (`eval_results.json`):

| Metric | Result (`openai/gpt-oss-120b`) |
| :--- | :---: |
| **Total Benchmark Cases** | 10 |
| **First-Pass SQL Execution Rate** | **100.0%** (10/10) |
| **Post-Retry SQL Execution Rate** | **100.0%** (10/10) |
| **Exact Result Match Accuracy** | **90.0%** (9/10)* |
| **Average End-to-End Latency** | **874.6 ms** |

*\*Note: On the single `EXEC_ONLY` case ("What are the top 3 SKUs by net revenue?"), the model produced a valid, accurate query that included `sku_id` alongside `sku_name` and `total_net_revenue`, causing a column-count mismatch against the 2-column ground-truth tuple rather than a numerical error.*

---

## Project Structure

```text
.
├── app_ui.py             # Entry point for redesigned Streamlit UI
├── app.py                # Core Text-to-SQL pipeline, retry loop, summarizer & classic UI
├── ui_components.py      # Stateless UI building blocks (cards, badges, tabs, charts)
├── ui_theme.py           # Design tokens, typography, and custom CSS
├── mcp_server.py         # Model Context Protocol (MCP) server & SQL safety guardrails
├── seed_db.py            # Deterministic SQLite schema & synthetic D2C data seeder
├── eval.py               # Automated Text-to-SQL evaluation harness
├── eval_results.json     # Recorded benchmark metrics and generated SQL logs
└── retail_analytics.db   # Local SQLite database (auto-generated if missing)
```

---

## Getting Started

### 1. Prerequisites
- Python 3.10+
- A [Groq API key](https://console.groq.com/)

### 2. Installation
```bash
git clone <your-repo-url>
cd <your-repo-directory>

python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

pip install streamlit groq pandas plotly python-dotenv mcp tabulate
```

### 3. Environment Configuration
Create a `.env` file in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
```

### 4. Seed the Database (Optional)
The database is automatically created on first launch, or you can seed it manually:
```bash
python seed_db.py
```

### 5. Run the Application
- **Redesigned UI (Recommended):**
  ```bash
  streamlit run app_ui.py
  ```
- **Classic UI:**
  ```bash
  streamlit run app.py
  ```
- **Standalone MCP Server:**
  ```bash
  python mcp_server.py
  ```
- **Run the Evaluation Benchmark:**
  ```bash
  python eval.py
  ```

---

## Example Questions to Try

- *"Compare total net revenue and gross margin % across brands."*
- *"Which sales channels drive the highest net revenue and average discount?"*
- *"Show top 5 SKUs by total units sold on Quick Commerce channels."*
- *"List all SKUs and warehouses where stock on hand is below reorder level."*
- *"What is the monthly net revenue trend across regions?"*
