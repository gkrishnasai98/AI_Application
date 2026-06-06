"""Shared Genie tool — available to all sub-agents.

Sends a natural language question to Databricks Genie for NL-to-SQL.
Falls back gracefully if Genie is not configured or returns an error.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from langchain_core.tools import tool

from integrations.genie_client import GenieResult, ask_genie, is_genie_available


def _format_genie_result(result: GenieResult) -> str:
    """Format Genie result as a JSON string the agent can use."""
    if not result.success:
        return json.dumps({"genie_status": "failed", "error": result.error})

    if not result.rows:
        return json.dumps({
            "genie_status": "success",
            "description": result.description,
            "sql": result.sql,
            "data": [],
        }, default=str)

    return json.dumps({
        "genie_status": "success",
        "description": result.description,
        "sql": result.sql,
        "columns": result.columns,
        "data": result.rows[:50],
    }, default=str, indent=2)


def _run_async(coro):
    """Run an async coroutine from a sync context, handling nested event loops."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        new_loop = asyncio.new_event_loop()
        try:
            return new_loop.run_until_complete(coro)
        finally:
            new_loop.close()
    else:
        return asyncio.run(coro)


@tool
def ask_genie_tool(question: str) -> str:
    """Ask Databricks Genie a natural language question about AI platform metrics.
    Genie has access to cost, token, performance, developer experience, and adoption data.
    Returns structured JSON with query results or an error if Genie is unavailable.
    Use this FIRST before writing SQL manually — Genie understands metric views and
    generates optimal queries. If it fails, fall back to manual SQL query tools."""
    if not is_genie_available():
        return json.dumps({"genie_status": "unavailable", "error": "Genie not configured"})

    try:
        result = _run_async(ask_genie(question))
    except Exception as exc:
        return json.dumps({"genie_status": "error", "error": str(exc)[:200]})

    return _format_genie_result(result)


def get_genie_tool():
    """Return the Genie tool if Genie is available, else None."""
    if is_genie_available():
        return ask_genie_tool
    return None
