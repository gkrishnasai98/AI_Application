"""GitHub agent tools — scoped to github_* tables and v_devex_summary."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool

from db.query_engine import get_query_engine
from middleware.sql_guard import validate_sql


def _format_rows(rows: list[dict[str, Any]], limit: int = 50) -> str:
    if not rows:
        return "No results."
    return json.dumps(rows[:limit], default=str, indent=2)


@tool
def query_github_metrics(sql: str) -> str:
    """Execute a read-only SQL query against GitHub tables.
    Available: github_commits, github_pull_requests, github_repos,
    github_copilot_seats, v_devex_summary.
    Only SELECT statements are allowed."""
    is_safe, err = validate_sql(sql)
    if not is_safe:
        return f"Blocked: {err}"
    engine = get_query_engine()
    try:
        rows = engine.execute(sql.strip())
        return _format_rows(rows)
    except Exception as exc:
        return f"Query error: {exc}"


def get_github_tools() -> list:
    from agents.insights.chart_tools import generate_chart
    from agents.tools.genie_tool import get_genie_tool
    tools = [query_github_metrics, generate_chart]
    genie = get_genie_tool()
    if genie:
        tools.insert(0, genie)
    return tools
