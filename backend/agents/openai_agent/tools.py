"""OpenAI agent tools — scoped to openai_usage and v_llm_token_summary."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool

from db.query_engine import get_query_engine
from middleware.sql_guard import validate_sql

ALLOWED_TABLES = {"openai_usage", "v_llm_token_summary"}


def _format_rows(rows: list[dict[str, Any]], limit: int = 50) -> str:
    if not rows:
        return "No results."
    return json.dumps(rows[:limit], default=str, indent=2)


@tool
def query_openai_metrics(sql: str) -> str:
    """Execute a read-only SQL query against OpenAI usage tables.
    Available tables: openai_usage, v_llm_token_summary (filter source='openai').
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


def get_openai_tools() -> list:
    from agents.insights.chart_tools import generate_chart
    from agents.tools.genie_tool import get_genie_tool
    tools = [query_openai_metrics, generate_chart]
    genie = get_genie_tool()
    if genie:
        tools.insert(0, genie)
    return tools
