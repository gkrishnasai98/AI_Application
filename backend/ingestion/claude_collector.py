"""Claude / Anthropic usage collector.

Supports two modes:
- Real mode: reads from OTel JSON export or Anthropic API (if ANTHROPIC_API_KEY set)
- Demo/seed mode: returns skipped (governance_seed.py handles demo data)
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from config import get_settings
from db.query_engine import get_query_engine

logger = logging.getLogger(__name__)

CLAUDE_COLUMNS = [
    "event_id", "timestamp", "user_id", "user_email", "team", "repo",
    "branch", "jira_ticket", "session_id", "trace_id", "span_id",
    "provider", "tool", "model", "input_tokens", "output_tokens",
    "cache_creation_input_tokens", "cache_read_input_tokens", "total_tokens",
    "estimated_cost", "latency_ms", "tool_call_count", "mcp_server",
    "mcp_tool_name", "command_type", "permission_required", "permission_decision",
    "risk_tier", "use_case", "outcome", "error_flag",
]


async def collect_claude_usage() -> dict[str, Any]:
    """Collect Claude usage events from OTel export or local fixture."""
    settings = get_settings()

    fixture_path = Path(settings.duckdb_path).parent / "claude_events.json"
    if not fixture_path.exists() and not settings.anthropic_api_key:
        return {"status": "skipped", "reason": "No Claude data source (set ANTHROPIC_API_KEY or provide claude_events.json)", "rows": 0}

    engine = get_query_engine()

    if fixture_path.exists():
        try:
            events = json.loads(fixture_path.read_text())
            if not events:
                return {"status": "skipped", "reason": "claude_events.json is empty", "rows": 0}

            engine.clear_table("claude_usage_events")
            rows = []
            for e in events:
                rows.append(tuple(e.get(col) for col in CLAUDE_COLUMNS))

            placeholders = ", ".join(["?"] * len(CLAUDE_COLUMNS))
            col_list = ", ".join(CLAUDE_COLUMNS)
            engine.execute_many(
                f"INSERT INTO claude_usage_events ({col_list}) VALUES ({placeholders})",
                rows,
            )
            return {"status": "ok", "rows": len(rows), "source": "fixture"}
        except Exception as exc:
            logger.warning("Claude fixture ingestion failed: %s", exc)
            return {"status": "error", "reason": str(exc), "rows": 0}

    return {"status": "skipped", "reason": "Anthropic API collector not yet implemented", "rows": 0}
