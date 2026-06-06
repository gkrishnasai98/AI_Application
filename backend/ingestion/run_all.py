"""Run all data ingestion collectors."""

from __future__ import annotations

import logging
from typing import Any

from config import get_settings
from ingestion.claude_collector import collect_claude_usage
from ingestion.cursor_collector import collect_cursor_sessions
from ingestion.github_collector import collect_github_data
from ingestion.governance_mapper import derive_governance_from_telemetry
from ingestion.governance_seed import seed_governance_data
from ingestion.langfuse_collector import collect_langfuse_traces
from ingestion.openai_collector import collect_openai_usage
from ingestion.seed_data import seed_all_tables

logger = logging.getLogger(__name__)


async def _safe_run(name: str, coro) -> dict[str, Any]:
    try:
        return await coro
    except Exception as exc:
        logger.warning("Ingestion %s failed: %s", name, exc)
        return {"status": "error", "reason": f"{name}: {exc}"}


def _safe_run_sync(name: str, fn) -> dict[str, Any]:
    try:
        return fn()
    except Exception as exc:
        logger.warning("Ingestion %s failed: %s", name, exc)
        return {"status": "error", "reason": f"{name}: {exc}"}


def _sync_to_databricks() -> dict[str, Any]:
    """Replicate current DuckDB data to Databricks if credentials are configured (dual-write)."""
    settings = get_settings()
    if not all([settings.databricks_host, settings.databricks_token, settings.databricks_warehouse_id]):
        return {"status": "skipped", "reason": "Databricks credentials not configured"}

    try:
        from ingestion.databricks_writer import is_available
        if not is_available():
            return {"status": "skipped", "reason": "Databricks not reachable"}
    except Exception as exc:
        return {"status": "error", "reason": f"Databricks check failed: {exc}"}

    from db.query_engine import get_query_engine
    from ingestion import databricks_writer

    engine = get_query_engine()
    synced_tables: dict[str, int] = {}

    table_configs = [
        ("openai_usage", ["usage_date", "model", "requests", "prompt_tokens", "completion_tokens", "total_tokens", "cost_usd", "openai_user"]),
        ("github_repos", ["repo_name", "owner", "language", "stars", "forks", "created_at", "pushed_at"]),
        ("github_commits", ["commit_sha", "repo", "author_login", "author_email", "commit_date", "lines_added", "lines_deleted", "message"]),
        ("github_pull_requests", ["pr_id", "repo", "pr_number", "author_login", "created_at", "merged_at", "state", "additions", "deletions", "review_count", "comments"]),
        ("github_copilot_seats", ["login", "org_name", "last_activity_at", "plan_type", "editor", "last_editor_used", "is_active"]),
        ("cursor_sessions", ["session_id", "session_date", "model_used", "tokens_estimated", "duration_mins", "session_type", "cursor_user"]),
        ("langfuse_traces", ["trace_id", "timestamp", "user_id", "model", "prompt_tokens", "completion_tokens", "total_tokens", "latency_ms", "cost_usd", "tool_calls", "prompt_text"]),
        ("unified_users", ["canonical_id", "github_login", "github_email", "openai_user", "cursor_user", "full_name"]),
    ]

    for table_name, columns in table_configs:
        try:
            col_list = ", ".join(columns)
            rows_raw = engine.execute(f"SELECT {col_list} FROM {table_name}")
            if not rows_raw:
                synced_tables[table_name] = 0
                continue

            rows = [tuple(row[c] for c in columns) for row in rows_raw]
            databricks_writer.clear_table(table_name)
            count = databricks_writer.execute_many(table_name, columns, rows)
            synced_tables[table_name] = count
        except Exception as exc:
            logger.warning("Databricks sync for %s failed: %s", table_name, exc)
            synced_tables[table_name] = -1

    return {"status": "ok", "tables_synced": synced_tables}


async def run_all_ingestion() -> dict[str, Any]:
    """Run real API ingestion first, then seed fills any tables left empty."""

    # Step 1: Run real API collectors (each clears its table then writes)
    # Langfuse first so OpenAI collector can fall back to trace data if org API fails
    langfuse = await _safe_run("langfuse", collect_langfuse_traces())
    github = await _safe_run("github", collect_github_data())
    cursor = _safe_run_sync("cursor", collect_cursor_sessions)
    openai = await _safe_run("openai", collect_openai_usage())
    claude = await _safe_run("claude", collect_claude_usage())

    # Step 2: Seed fills tables that are still empty (only when enabled)
    settings = get_settings()
    if settings.enable_seed_data:
        seed_result = _safe_run_sync("seed", seed_all_tables)
    else:
        seed_result = {"status": "skipped", "reason": "ENABLE_SEED_DATA is False"}

    # Step 2b: Derive governance data from real telemetry (model inventory, policy events)
    governance_derived = _safe_run_sync("governance_derive", derive_governance_from_telemetry)

    # Step 2c: Governance seed only runs in DEMO_MODE (explicit demo data button handles it otherwise)
    if settings.demo_mode:
        governance_seed_result = _safe_run_sync("governance_seed", lambda: seed_governance_data(force=True))
    else:
        governance_seed_result = {"status": "skipped", "reason": "DEMO_MODE is False"}

    # Step 3: Sync to Databricks only when DATA_ENGINE=databricks
    if settings.data_engine == "databricks":
        databricks_sync = _safe_run_sync("databricks_sync", _sync_to_databricks)
    else:
        databricks_sync = {"status": "skipped", "reason": "DATA_ENGINE is duckdb"}

    # Step 4: Refresh materialized aggregate tables
    from ingestion.materialize import refresh_all_aggregates
    materialize_result = _safe_run_sync("materialize", refresh_all_aggregates)

    results = {
        "langfuse": langfuse,
        "github": github,
        "cursor": cursor,
        "openai": openai,
        "claude": claude,
        "seed": seed_result,
        "governance_derived": governance_derived,
        "governance_seed": governance_seed_result,
        "databricks_sync": databricks_sync,
        "materialize": materialize_result,
    }

    errors = [k for k, v in results.items() if v.get("status") == "error"]
    skipped = [k for k, v in results.items() if v.get("status") == "skipped"]
    status = "ok" if not errors else "partial"
    return {"status": status, "errors": errors, "skipped": skipped, "results": results}
