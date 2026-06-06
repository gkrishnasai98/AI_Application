"""Monitoring agent tools."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

from langchain_core.tools import tool

from config import get_settings
from db.query_engine import get_query_engine

_db = None


def set_monitoring_db(db) -> None:
    global _db
    _db = db


@tool
def check_token_budget(user_id: str = "user-demo") -> str:
    """Check remaining daily LLM token budget for a user."""
    settings = get_settings()
    engine = get_query_engine()
    safe_user = user_id.replace("'", "''")
    rows = engine.execute(
        f"""
        SELECT COALESCE(SUM(total_tokens), 0) AS used
        FROM langfuse_traces
        WHERE user_id = '{safe_user}'
          AND timestamp >= CURRENT_DATE
        """
    )
    used = int(rows[0]["used"]) if rows else 0
    budget = settings.daily_token_budget
    remaining = max(budget - used, 0)
    return json.dumps(
        {
            "user_id": user_id,
            "daily_budget": budget,
            "used_today": used,
            "remaining": remaining,
            "allowed": used < budget,
        },
        indent=2,
    )


@tool
def audit_prompts(hours: int = 24) -> str:
    """Review recent agent prompt traces from langfuse_traces table."""
    engine = get_query_engine()
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    rows = engine.execute(
        f"""
        SELECT trace_id, timestamp, user_id, model, total_tokens, cost_usd, latency_ms, tool_calls,
               LEFT(prompt_text, 200) AS prompt_preview
        FROM langfuse_traces
        WHERE timestamp >= '{since.isoformat()}'
        ORDER BY timestamp DESC
        LIMIT 50
        """
    )
    return json.dumps(rows, default=str, indent=2)


@tool
def get_agent_usage_summary(days: int = 7) -> str:
    """Summarize demo agent usage from v_agent_usage view."""
    engine = get_query_engine()
    rows = engine.execute(
        f"""
        SELECT *
        FROM v_agent_usage
        WHERE usage_date >= CURRENT_DATE - INTERVAL '{int(days)} days'
        ORDER BY usage_date DESC
        """
    )
    return json.dumps(rows, default=str, indent=2)


def get_monitoring_tools() -> list:
    from agents.tools.genie_tool import get_genie_tool
    tools = [check_token_budget, audit_prompts, get_agent_usage_summary]
    genie = get_genie_tool()
    if genie:
        tools.insert(0, genie)
    return tools
