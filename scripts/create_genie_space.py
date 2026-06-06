#!/usr/bin/env python3
"""Create a Databricks Genie Space with all metric views.

Usage:
    python scripts/create_genie_space.py          # Create the space
    python scripts/create_genie_space.py --dry-run # Print the payload without creating

Requires: DATABRICKS_HOST, DATABRICKS_TOKEN, DATABRICKS_WAREHOUSE_ID in .env
Output: Prints the Space ID to add to .env as DATABRICKS_GENIE_SPACE_ID

Manual alternative:
    1. Go to https://dbc-0ff530d7-2c71.cloud.databricks.com/
    2. Navigate to AI/BI Genie in the left sidebar
    3. Click "New Genie Space"
    4. Title: "AI Platform Analytics"
    5. SQL Warehouse: select your warehouse (fa4c108674486c7c)
    6. Add data sources (metric views):
       - workspace.ai_demo.cost_metric_view
       - workspace.ai_demo.token_metric_view
       - workspace.ai_demo.performance_metric_view
       - workspace.ai_demo.devex_metric_view
       - workspace.ai_demo.adoption_metric_view
    7. Add instructions: "This space covers AI platform analytics..."
    8. Add sample questions (see SAMPLE_QUESTIONS below)
    9. Copy the Space ID from the URL (after /genie/rooms/)
    10. Add to .env: DATABRICKS_GENIE_SPACE_ID=<space-id>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "backend"))

from dotenv import load_dotenv

load_dotenv(ROOT_DIR / ".env")

CATALOG = os.environ.get("DATABRICKS_CATALOG", "workspace")
SCHEMA = os.environ.get("DATABRICKS_SCHEMA", "ai_demo")

METRIC_VIEWS = [
    f"{CATALOG}.{SCHEMA}.cost_metric_view",
    f"{CATALOG}.{SCHEMA}.token_metric_view",
    f"{CATALOG}.{SCHEMA}.performance_metric_view",
    f"{CATALOG}.{SCHEMA}.devex_metric_view",
    f"{CATALOG}.{SCHEMA}.adoption_metric_view",
]

SAMPLE_QUESTIONS = [
    "What was our total AI spend this week?",
    "Show daily token consumption trend for the last 7 days",
    "What is the P95 latency by model?",
    "Which developers merged the most PRs this week?",
    "How many active users do we have across all tools?",
    "Compare cost per 1000 tokens across models",
]

INSTRUCTIONS = """This space covers AI platform analytics including costs, token usage, performance, developer experience, and tool adoption.

Key rules:
- Always filter by grain dimension: 'hourly' for real-time, 'daily' for day-level, 'weekly' for trends
- For cost questions, use the cost_metric_view (measures: total_cost, avg_cost_per_request, avg_cost_per_1k_tokens)
- For token questions, use the token_metric_view (measures: total_tokens_consumed, total_input_tokens, total_output_tokens)
- For latency/performance, use the performance_metric_view (measures: avg_latency, p95_latency, total_requests)
- For developer productivity, use the devex_metric_view (measures: total_commits, total_prs_merged, avg_pr_cycle_time)
- For adoption/users, use the adoption_metric_view (measures: total_active_users, avg_tool_adoption_rate)
- Default to grain='daily' unless user asks for hourly or weekly
- Round monetary values to 4 decimal places
- Format large token numbers with commas
"""

EXAMPLE_SQLS = [
    {
        "question": ["What was our total AI spend this week?"],
        "sql": [
            "SELECT SUM(total_cost_usd) as total_spend\n",
            "FROM workspace.ai_demo.cost_metrics_source\n",
            "WHERE grain = 'daily'\n",
            "AND period_start >= DATE_TRUNC('week', CURRENT_DATE)",
        ],
    },
    {
        "question": ["Show P95 latency by model"],
        "sql": [
            "SELECT model, AVG(p95_latency_ms) as p95_latency\n",
            "FROM workspace.ai_demo.performance_metrics_source\n",
            "WHERE grain = 'daily'\n",
            "GROUP BY model\n",
            "ORDER BY p95_latency DESC",
        ],
    },
    {
        "question": ["How many active users across all tools this week?"],
        "sql": [
            "SELECT SUM(active_users) as total_active, SUM(openai_users) as openai,\n",
            "  SUM(cursor_users) as cursor, SUM(github_users) as github\n",
            "FROM workspace.ai_demo.adoption_metrics_source\n",
            "WHERE grain = 'weekly'\n",
            "AND period_start >= DATE_TRUNC('week', CURRENT_DATE)",
        ],
    },
]


def build_serialized_space() -> str:
    """Build the serialized_space JSON for the Genie Space API."""
    import uuid

    space_config = {
        "version": 1,
        "config": {
            "sample_questions": [
                {"id": uuid.uuid4().hex, "question": [q]} for q in SAMPLE_QUESTIONS
            ]
        },
        "data_sources": {
            "metric_views": [
                {"identifier": mv} for mv in METRIC_VIEWS
            ]
        },
        "instructions": {
            "text_instructions": [
                {"id": uuid.uuid4().hex, "content": [INSTRUCTIONS]}
            ],
            "example_question_sqls": [
                {"id": uuid.uuid4().hex, **ex} for ex in EXAMPLE_SQLS
            ],
        },
    }
    return json.dumps(space_config)


def create_space(dry_run: bool = False):
    host = os.environ.get("DATABRICKS_HOST", "").rstrip("/")
    token = os.environ.get("DATABRICKS_TOKEN", "")
    warehouse_id = os.environ.get("DATABRICKS_WAREHOUSE_ID", "")

    if not all([host, token, warehouse_id]):
        print("ERROR: DATABRICKS_HOST, DATABRICKS_TOKEN, and DATABRICKS_WAREHOUSE_ID must be set")
        sys.exit(1)

    payload = {
        "title": "AI Platform Analytics",
        "description": "Genie Space for querying AI platform metrics — cost, tokens, performance, developer experience, and adoption.",
        "warehouse_id": warehouse_id,
        "serialized_space": build_serialized_space(),
    }

    if dry_run:
        print("=== DRY RUN — Payload that would be sent ===\n")
        print(json.dumps(payload, indent=2))
        print(f"\n=== Endpoint: POST {host}/api/2.0/genie/spaces ===")
        return

    import httpx

    url = f"{host}/api/2.0/genie/spaces"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    print(f"Creating Genie Space at {host}...")
    resp = httpx.post(url, json=payload, headers=headers, timeout=30)

    if resp.status_code in (200, 201):
        data = resp.json()
        space_id = data.get("space_id", "")
        print(f"\nGenie Space created successfully!")
        print(f"  Space ID: {space_id}")
        print(f"  Title: {data.get('title')}")
        print(f"\nAdd to your .env:")
        print(f"  DATABRICKS_GENIE_SPACE_ID={space_id}")
    else:
        print(f"ERROR: {resp.status_code}")
        print(resp.text)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Create Databricks Genie Space")
    parser.add_argument("--dry-run", action="store_true", help="Print payload without creating")
    args = parser.parse_args()
    create_space(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
