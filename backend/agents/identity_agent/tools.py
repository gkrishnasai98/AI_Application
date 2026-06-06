"""Identity agent tools — cross-tool user resolution and 360-degree views."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool

from db.query_engine import get_query_engine


def _format_rows(rows: list[dict[str, Any]], limit: int = 50) -> str:
    if not rows:
        return "No results."
    return json.dumps(rows[:limit], default=str, indent=2)


@tool
def resolve_user_identity(identifier: str) -> str:
    """Find a user by GitHub login, email, name, or canonical id."""
    engine = get_query_engine()
    safe = identifier.replace("'", "''")
    sql = f"""
    SELECT *
    FROM unified_users
    WHERE canonical_id ILIKE '%{safe}%'
       OR github_login ILIKE '%{safe}%'
       OR github_email ILIKE '%{safe}%'
       OR full_name ILIKE '%{safe}%'
       OR openai_user ILIKE '%{safe}%'
       OR cursor_user ILIKE '%{safe}%'
    LIMIT 10
    """
    rows = engine.execute(sql)
    return _format_rows(rows)


@tool
def get_user_360_view(canonical_id: str) -> str:
    """Get cross-tool metrics for a user by canonical_id or github_login."""
    engine = get_query_engine()
    safe = canonical_id.replace("'", "''")
    rows = engine.execute(
        f"SELECT * FROM v_cross_tool_metrics WHERE canonical_id = '{safe}'"
    )
    if not rows:
        rows = engine.execute(
            f"SELECT * FROM v_cross_tool_metrics WHERE github_login ILIKE '%{safe}%'"
        )
    return _format_rows(rows)


@tool
def query_identity_metrics(sql: str) -> str:
    """Execute a read-only SQL query against identity and cross-tool tables.
    Available: unified_users, v_cross_tool_metrics, v_tool_adoption.
    Only SELECT statements are allowed."""
    engine = get_query_engine()
    try:
        rows = engine.execute(sql.strip())
        return _format_rows(rows)
    except Exception as exc:
        return f"Query error: {exc}"


def get_identity_tools() -> list:
    from agents.insights.chart_tools import generate_chart
    from agents.tools.genie_tool import get_genie_tool
    tools = [resolve_user_identity, get_user_360_view, query_identity_metrics, generate_chart]
    genie = get_genie_tool()
    if genie:
        tools.insert(0, genie)
    return tools
