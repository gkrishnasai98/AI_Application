"""Refresh materialized metric aggregate tables.

Runs truncate + INSERT SELECT for each aggregate table at all time grains.
Called after data ingestion completes. Always operates on DuckDB directly
since that is the local analytics store; Databricks gets data via sync.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import duckdb

from config import get_settings

logger = logging.getLogger(__name__)

AGGREGATE_TABLES = [
    "m_cost_hourly", "m_cost_daily", "m_cost_weekly",
    "m_tokens_hourly", "m_tokens_daily", "m_tokens_weekly",
    "m_performance_hourly", "m_performance_daily", "m_performance_weekly",
    "m_devex_daily", "m_devex_weekly",
    "m_adoption_daily", "m_adoption_weekly",
    "m_governance_daily", "m_governance_weekly",
    "m_claude_usage_daily", "m_claude_usage_weekly",
    "m_policy_events_daily", "m_approval_events_daily",
]


def _get_duckdb_conn() -> duckdb.DuckDBPyConnection:
    settings = get_settings()
    db_path = Path(settings.duckdb_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(db_path))


def _get_budget() -> int:
    return get_settings().daily_token_budget


# ─── COST REFRESH SQL ───────────────────────────────────────────────

_COST_BASE = """
SELECT
    {period_expr} AS period_start,
    source,
    model,
    user_identifier,
    SUM(cost_usd) AS total_cost_usd,
    CASE WHEN SUM(total_requests) > 0 THEN SUM(cost_usd) / SUM(total_requests) ELSE 0 END AS avg_cost_per_request,
    CASE WHEN SUM(total_tokens) > 0 THEN SUM(cost_usd) / SUM(total_tokens) * 1000 ELSE 0 END AS cost_per_1k_tokens,
    CASE WHEN {budget} > 0 THEN LEAST(SUM(total_tokens) * 100.0 / {budget}, 100) ELSE 0 END AS budget_utilization_pct,
    SUM(total_requests)::INTEGER AS request_count
FROM v_llm_token_summary
GROUP BY {period_expr}, source, model, user_identifier
"""

_COST_HOURLY = _COST_BASE.format(
    period_expr="DATE_TRUNC('hour', usage_date::TIMESTAMP)",
    budget="{budget}",
)

_COST_DAILY = _COST_BASE.format(
    period_expr="usage_date",
    budget="{budget}",
)

_COST_WEEKLY = _COST_BASE.format(
    period_expr="DATE_TRUNC('week', usage_date)::DATE",
    budget="{budget}",
)


# ─── TOKEN REFRESH SQL ──────────────────────────────────────────────

_TOKENS_BASE = """
SELECT
    {period_expr} AS period_start,
    source,
    model,
    SUM(total_tokens) AS total_tokens,
    SUM(prompt_tokens) AS input_tokens,
    SUM(completion_tokens) AS output_tokens,
    CASE WHEN SUM(total_requests) > 0 THEN SUM(total_tokens)::DOUBLE / SUM(total_requests) ELSE 0 END AS avg_tokens_per_request,
    CASE WHEN SUM(completion_tokens) > 0 THEN SUM(prompt_tokens)::DOUBLE / SUM(completion_tokens) ELSE 0 END AS input_output_ratio,
    0.0 AS token_growth_rate_pct
FROM v_llm_token_summary
GROUP BY {period_expr}, source, model
"""

_TOKENS_HOURLY = _TOKENS_BASE.format(period_expr="DATE_TRUNC('hour', usage_date::TIMESTAMP)")
_TOKENS_DAILY = _TOKENS_BASE.format(period_expr="usage_date")
_TOKENS_WEEKLY = _TOKENS_BASE.format(period_expr="DATE_TRUNC('week', usage_date)::DATE")


# ─── PERFORMANCE REFRESH SQL ────────────────────────────────────────

_PERF_BASE = """
SELECT
    {period_expr} AS period_start,
    model,
    AVG(latency_ms) AS avg_latency_ms,
    PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95_latency_ms,
    MAX(latency_ms) AS max_latency_ms,
    COUNT(*)::INTEGER AS total_requests,
    CASE WHEN MAX(timestamp) > MIN(timestamp)
         THEN COUNT(*)::DOUBLE / (EXTRACT(EPOCH FROM (MAX(timestamp) - MIN(timestamp))) / 60.0 + 0.001)
         ELSE COUNT(*)::DOUBLE END AS requests_per_minute,
    CASE WHEN COUNT(*) > 0 THEN SUM(CASE WHEN tool_calls > 0 THEN 1 ELSE 0 END)::DOUBLE / COUNT(*) ELSE 0 END AS tool_call_rate
FROM langfuse_traces
GROUP BY {period_expr}, model
"""

_PERF_HOURLY = _PERF_BASE.format(period_expr="DATE_TRUNC('hour', timestamp)")
_PERF_DAILY = _PERF_BASE.format(period_expr="DATE_TRUNC('day', timestamp)::DATE")
_PERF_WEEKLY = _PERF_BASE.format(period_expr="DATE_TRUNC('week', timestamp)::DATE")


# ─── DEVEX REFRESH SQL ──────────────────────────────────────────────

_DEVEX_BASE = """
SELECT
    {period_expr} AS period_start,
    COALESCE(c.author_login, p.author_login) AS author_login,
    COUNT(DISTINCT c.commit_sha)::INTEGER AS commits,
    COUNT(DISTINCT CASE WHEN p.state IS NOT NULL THEN p.pr_id END)::INTEGER AS prs_opened,
    COUNT(DISTINCT CASE WHEN p.merged_at IS NOT NULL THEN p.pr_id END)::INTEGER AS prs_merged,
    AVG(CASE WHEN p.merged_at IS NOT NULL AND p.created_at IS NOT NULL
        THEN EXTRACT(EPOCH FROM (p.merged_at - p.created_at)) / 3600.0 END) AS avg_pr_cycle_hours,
    CASE WHEN COUNT(DISTINCT c.commit_sha) > 0
         THEN (COALESCE(SUM(c.lines_added), 0) + COALESCE(SUM(c.lines_deleted), 0))::DOUBLE / COUNT(DISTINCT c.commit_sha)
         ELSE 0 END AS avg_lines_per_commit,
    0.0 AS review_turnaround_hours
FROM github_commits c
FULL OUTER JOIN github_pull_requests p ON c.author_login = p.author_login
    AND {commit_period} = {pr_period}
WHERE COALESCE(c.author_login, p.author_login) IS NOT NULL
GROUP BY {period_expr}, COALESCE(c.author_login, p.author_login)
"""

_DEVEX_DAILY = _DEVEX_BASE.format(
    period_expr="COALESCE(DATE_TRUNC('day', c.commit_date)::DATE, DATE_TRUNC('day', p.created_at)::DATE)",
    commit_period="DATE_TRUNC('day', c.commit_date)::DATE",
    pr_period="DATE_TRUNC('day', p.created_at)::DATE",
)

_DEVEX_WEEKLY = _DEVEX_BASE.format(
    period_expr="COALESCE(DATE_TRUNC('week', c.commit_date)::DATE, DATE_TRUNC('week', p.created_at)::DATE)",
    commit_period="DATE_TRUNC('week', c.commit_date)::DATE",
    pr_period="DATE_TRUNC('week', p.created_at)::DATE",
)


# ─── ADOPTION REFRESH SQL ───────────────────────────────────────────

_ADOPTION_BASE = """
WITH all_activity AS (
    SELECT usage_date AS dt, openai_user AS uid, 'openai' AS tool FROM openai_usage
    UNION ALL
    SELECT session_date AS dt, cursor_user AS uid, 'cursor' AS tool FROM cursor_sessions
    UNION ALL
    SELECT DATE_TRUNC('day', commit_date)::DATE AS dt, author_login AS uid, 'github' AS tool FROM github_commits
    UNION ALL
    SELECT DATE_TRUNC('day', timestamp)::DATE AS dt, user_id AS uid, 'agent' AS tool FROM langfuse_traces
),
period_activity AS (
    SELECT
        {period_expr} AS period_start,
        uid,
        tool
    FROM all_activity
    WHERE uid IS NOT NULL
),
user_tools AS (
    SELECT period_start, uid, COUNT(DISTINCT tool) AS tools_used
    FROM period_activity GROUP BY period_start, uid
)
SELECT
    pa.period_start,
    COUNT(DISTINCT pa.uid)::INTEGER AS active_users,
    0::INTEGER AS new_users,
    COUNT(DISTINCT CASE WHEN pa.tool = 'openai' THEN pa.uid END)::INTEGER AS openai_users,
    COUNT(DISTINCT CASE WHEN pa.tool = 'cursor' THEN pa.uid END)::INTEGER AS cursor_users,
    COUNT(DISTINCT CASE WHEN pa.tool = 'github' THEN pa.uid END)::INTEGER AS github_users,
    COUNT(DISTINCT CASE WHEN pa.tool = 'agent' THEN pa.uid END)::INTEGER AS agent_users,
    CASE WHEN COUNT(DISTINCT pa.uid) > 0
         THEN COUNT(*)::DOUBLE / COUNT(DISTINCT pa.uid) ELSE 0 END AS avg_sessions_per_user,
    CASE WHEN COUNT(DISTINCT pa.uid) > 0
         THEN (SELECT COUNT(DISTINCT uid) FROM user_tools ut WHERE ut.period_start = pa.period_start AND ut.tools_used >= 2)::DOUBLE
              / COUNT(DISTINCT pa.uid) * 100 ELSE 0 END AS tool_adoption_rate_pct
FROM period_activity pa
GROUP BY pa.period_start
"""

_ADOPTION_DAILY = _ADOPTION_BASE.format(period_expr="dt")
_ADOPTION_WEEKLY = _ADOPTION_BASE.format(period_expr="DATE_TRUNC('week', dt)::DATE")


# ─── GOVERNANCE REFRESH SQL ────────────────────────────────────────

_GOVERNANCE_DAILY = """
SELECT
    period_start,
    provider,
    model,
    team,
    use_case,
    risk_tier,
    SUM(total_tokens) AS total_tokens,
    SUM(total_cost_usd) AS total_cost_usd,
    SUM(session_count)::INTEGER AS session_count,
    0::INTEGER AS policy_violations,
    SUM(high_risk_sessions)::INTEGER AS high_risk_sessions
FROM (
    SELECT
        CAST(timestamp AS DATE) AS period_start,
        provider,
        model,
        team,
        use_case,
        risk_tier,
        total_tokens,
        estimated_cost AS total_cost_usd,
        1 AS session_count,
        CASE WHEN risk_tier = 'high' THEN 1 ELSE 0 END AS high_risk_sessions
    FROM claude_usage_events
    UNION ALL
    SELECT
        usage_date AS period_start,
        'openai' AS provider,
        model,
        'org' AS team,
        'uc-code-assist' AS use_case,
        CASE
            WHEN model LIKE 'o3%' OR model LIKE 'o1%' THEN 'medium'
            WHEN model LIKE 'gpt-4%' AND model NOT LIKE '%mini%' THEN 'medium'
            ELSE 'low'
        END AS risk_tier,
        total_tokens,
        cost_usd AS total_cost_usd,
        requests AS session_count,
        0 AS high_risk_sessions
    FROM openai_usage
    WHERE model IS NOT NULL AND model != 'unknown'
) combined
GROUP BY period_start, provider, model, team, use_case, risk_tier
"""

_GOVERNANCE_WEEKLY = """
SELECT
    period_start,
    provider,
    model,
    team,
    use_case,
    risk_tier,
    SUM(total_tokens) AS total_tokens,
    SUM(total_cost_usd) AS total_cost_usd,
    SUM(session_count)::INTEGER AS session_count,
    0::INTEGER AS policy_violations,
    SUM(high_risk_sessions)::INTEGER AS high_risk_sessions
FROM (
    SELECT
        DATE_TRUNC('week', timestamp)::DATE AS period_start,
        provider,
        model,
        team,
        use_case,
        risk_tier,
        total_tokens,
        estimated_cost AS total_cost_usd,
        1 AS session_count,
        CASE WHEN risk_tier = 'high' THEN 1 ELSE 0 END AS high_risk_sessions
    FROM claude_usage_events
    UNION ALL
    SELECT
        DATE_TRUNC('week', usage_date)::DATE AS period_start,
        'openai' AS provider,
        model,
        'org' AS team,
        'uc-code-assist' AS use_case,
        CASE
            WHEN model LIKE 'o3%' OR model LIKE 'o1%' THEN 'medium'
            WHEN model LIKE 'gpt-4%' AND model NOT LIKE '%mini%' THEN 'medium'
            ELSE 'low'
        END AS risk_tier,
        total_tokens,
        cost_usd AS total_cost_usd,
        requests AS session_count,
        0 AS high_risk_sessions
    FROM openai_usage
    WHERE model IS NOT NULL AND model != 'unknown'
) combined
GROUP BY period_start, provider, model, team, use_case, risk_tier
"""


# ─── CLAUDE USAGE REFRESH SQL ──────────────────────────────────────

_CLAUDE_USAGE_BASE = """
SELECT
    {period_expr} AS period_start,
    model,
    team,
    use_case,
    SUM(total_tokens) AS total_tokens,
    SUM(input_tokens) AS input_tokens,
    SUM(output_tokens) AS output_tokens,
    SUM(cache_creation_input_tokens) AS cache_creation_tokens,
    SUM(cache_read_input_tokens) AS cache_read_tokens,
    SUM(estimated_cost) AS total_cost_usd,
    COUNT(*)::INTEGER AS session_count,
    SUM(CASE WHEN mcp_server IS NOT NULL THEN 1 ELSE 0 END)::INTEGER AS mcp_calls,
    SUM(CASE WHEN permission_required THEN 1 ELSE 0 END)::INTEGER AS permission_requests,
    SUM(CASE WHEN error_flag THEN 1 ELSE 0 END)::INTEGER AS error_count
FROM claude_usage_events
GROUP BY {period_expr}, model, team, use_case
"""

_CLAUDE_USAGE_DAILY = _CLAUDE_USAGE_BASE.format(period_expr="CAST(timestamp AS DATE)")
_CLAUDE_USAGE_WEEKLY = _CLAUDE_USAGE_BASE.format(period_expr="DATE_TRUNC('week', timestamp)::DATE")


# ─── POLICY EVENTS REFRESH SQL ─────────────────────────────────────

_POLICY_EVENTS_DAILY = """
SELECT
    CAST(timestamp AS DATE) AS period_start,
    severity,
    use_case,
    COALESCE(
        (SELECT team FROM claude_usage_events c WHERE c.user_email = ai_policy_events.user_email LIMIT 1),
        'unknown'
    ) AS team,
    SUM(CASE WHEN policy_result = 'violation' THEN 1 ELSE 0 END)::INTEGER AS violation_count,
    SUM(CASE WHEN policy_result = 'warning' THEN 1 ELSE 0 END)::INTEGER AS warning_count,
    SUM(CASE WHEN remediation_status = 'open' THEN 1 ELSE 0 END)::INTEGER AS open_count,
    SUM(CASE WHEN remediation_status = 'resolved' THEN 1 ELSE 0 END)::INTEGER AS resolved_count
FROM ai_policy_events
GROUP BY CAST(timestamp AS DATE), severity, use_case, team
"""


# ─── APPROVAL EVENTS REFRESH SQL ───────────────────────────────────

_APPROVAL_EVENTS_DAILY = """
SELECT
    CAST(timestamp AS DATE) AS period_start,
    risk_tier,
    action_type,
    SUM(CASE WHEN approval_status = 'approved' THEN 1 ELSE 0 END)::INTEGER AS approved_count,
    SUM(CASE WHEN approval_status = 'denied' THEN 1 ELSE 0 END)::INTEGER AS denied_count,
    SUM(CASE WHEN approval_status = 'pending' THEN 1 ELSE 0 END)::INTEGER AS pending_count,
    COUNT(*)::INTEGER AS total_count
FROM ai_approval_events
GROUP BY CAST(timestamp AS DATE), risk_tier, action_type
"""


# ─── REFRESH ORCHESTRATION ──────────────────────────────────────────

_REFRESH_MAP: dict[str, str] = {
    "m_cost_hourly": _COST_HOURLY,
    "m_cost_daily": _COST_DAILY,
    "m_cost_weekly": _COST_WEEKLY,
    "m_tokens_hourly": _TOKENS_HOURLY,
    "m_tokens_daily": _TOKENS_DAILY,
    "m_tokens_weekly": _TOKENS_WEEKLY,
    "m_performance_hourly": _PERF_HOURLY,
    "m_performance_daily": _PERF_DAILY,
    "m_performance_weekly": _PERF_WEEKLY,
    "m_devex_daily": _DEVEX_DAILY,
    "m_devex_weekly": _DEVEX_WEEKLY,
    "m_adoption_daily": _ADOPTION_DAILY,
    "m_adoption_weekly": _ADOPTION_WEEKLY,
    "m_governance_daily": _GOVERNANCE_DAILY,
    "m_governance_weekly": _GOVERNANCE_WEEKLY,
    "m_claude_usage_daily": _CLAUDE_USAGE_DAILY,
    "m_claude_usage_weekly": _CLAUDE_USAGE_WEEKLY,
    "m_policy_events_daily": _POLICY_EVENTS_DAILY,
    "m_approval_events_daily": _APPROVAL_EVENTS_DAILY,
}


_TABLE_COLUMNS: dict[str, list[str]] = {
    "m_cost_hourly": ["period_start", "source", "model", "user_identifier", "total_cost_usd", "avg_cost_per_request", "cost_per_1k_tokens", "budget_utilization_pct", "request_count"],
    "m_cost_daily": ["period_start", "source", "model", "user_identifier", "total_cost_usd", "avg_cost_per_request", "cost_per_1k_tokens", "budget_utilization_pct", "request_count"],
    "m_cost_weekly": ["period_start", "source", "model", "user_identifier", "total_cost_usd", "avg_cost_per_request", "cost_per_1k_tokens", "budget_utilization_pct", "request_count"],
    "m_tokens_hourly": ["period_start", "source", "model", "total_tokens", "input_tokens", "output_tokens", "avg_tokens_per_request", "input_output_ratio", "token_growth_rate_pct"],
    "m_tokens_daily": ["period_start", "source", "model", "total_tokens", "input_tokens", "output_tokens", "avg_tokens_per_request", "input_output_ratio", "token_growth_rate_pct"],
    "m_tokens_weekly": ["period_start", "source", "model", "total_tokens", "input_tokens", "output_tokens", "avg_tokens_per_request", "input_output_ratio", "token_growth_rate_pct"],
    "m_performance_hourly": ["period_start", "model", "avg_latency_ms", "p95_latency_ms", "max_latency_ms", "total_requests", "requests_per_minute", "tool_call_rate"],
    "m_performance_daily": ["period_start", "model", "avg_latency_ms", "p95_latency_ms", "max_latency_ms", "total_requests", "requests_per_minute", "tool_call_rate"],
    "m_performance_weekly": ["period_start", "model", "avg_latency_ms", "p95_latency_ms", "max_latency_ms", "total_requests", "requests_per_minute", "tool_call_rate"],
    "m_devex_daily": ["period_start", "author_login", "commits", "prs_opened", "prs_merged", "avg_pr_cycle_hours", "avg_lines_per_commit", "review_turnaround_hours"],
    "m_devex_weekly": ["period_start", "author_login", "commits", "prs_opened", "prs_merged", "avg_pr_cycle_hours", "avg_lines_per_commit", "review_turnaround_hours"],
    "m_adoption_daily": ["period_start", "active_users", "new_users", "openai_users", "cursor_users", "github_users", "agent_users", "avg_sessions_per_user", "tool_adoption_rate_pct"],
    "m_adoption_weekly": ["period_start", "active_users", "new_users", "openai_users", "cursor_users", "github_users", "agent_users", "avg_sessions_per_user", "tool_adoption_rate_pct"],
    "m_governance_daily": ["period_start", "provider", "model", "team", "use_case", "risk_tier", "total_tokens", "total_cost_usd", "session_count", "policy_violations", "high_risk_sessions"],
    "m_governance_weekly": ["period_start", "provider", "model", "team", "use_case", "risk_tier", "total_tokens", "total_cost_usd", "session_count", "policy_violations", "high_risk_sessions"],
    "m_claude_usage_daily": ["period_start", "model", "team", "use_case", "total_tokens", "input_tokens", "output_tokens", "cache_creation_tokens", "cache_read_tokens", "total_cost_usd", "session_count", "mcp_calls", "permission_requests", "error_count"],
    "m_claude_usage_weekly": ["period_start", "model", "team", "use_case", "total_tokens", "input_tokens", "output_tokens", "cache_creation_tokens", "cache_read_tokens", "total_cost_usd", "session_count", "mcp_calls", "permission_requests", "error_count"],
    "m_policy_events_daily": ["period_start", "severity", "use_case", "team", "violation_count", "warning_count", "open_count", "resolved_count"],
    "m_approval_events_daily": ["period_start", "risk_tier", "action_type", "approved_count", "denied_count", "pending_count", "total_count"],
}


def _sync_aggregates_to_databricks(conn: duckdb.DuckDBPyConnection) -> dict[str, int | str]:
    """Replicate materialized aggregate data from DuckDB to Databricks."""
    settings = get_settings()
    if not all([settings.databricks_host, settings.databricks_token, settings.databricks_warehouse_id]):
        return {"databricks": "skipped (not configured)"}

    try:
        from ingestion.databricks_writer import is_available, clear_table, execute_many
        if not is_available():
            return {"databricks": "skipped (not reachable)"}
    except Exception as exc:
        return {"databricks": f"error: {str(exc)[:80]}"}

    db_results: dict[str, int | str] = {}
    for table, columns in _TABLE_COLUMNS.items():
        try:
            col_list = ", ".join(columns)
            result = conn.execute(f"SELECT {col_list} FROM {table}").fetchall()
            if not result:
                db_results[table] = 0
                continue
            rows = [tuple(row) for row in result]
            clear_table(table)
            count = execute_many(table, columns, rows)
            db_results[table] = count
        except Exception as exc:
            logger.warning("Databricks sync for %s failed: %s", table, exc)
            db_results[table] = f"error: {str(exc)[:80]}"

    return db_results


def refresh_all_aggregates() -> dict[str, Any]:
    """Truncate and reload all materialized aggregate tables in DuckDB, then sync to Databricks."""
    budget = _get_budget()
    results: dict[str, int | str] = {}

    conn = _get_duckdb_conn()
    try:
        mat_views_path = Path(get_settings().sql_dir) / "materialized_views.sql"
        if mat_views_path.exists():
            conn.execute(mat_views_path.read_text())

        for table, query_template in _REFRESH_MAP.items():
            try:
                conn.execute(f"DELETE FROM {table}")
                query = query_template.replace("{budget}", str(budget))
                insert_sql = f"INSERT INTO {table} {query}"
                conn.execute(insert_sql)
                result = conn.execute(f"SELECT COUNT(*) AS cnt FROM {table}").fetchone()
                results[table] = result[0] if result else 0
            except Exception as exc:
                logger.warning("Failed to refresh %s: %s", table, exc)
                results[table] = f"error: {str(exc)[:100]}"

        databricks_sync = _sync_aggregates_to_databricks(conn)
    finally:
        conn.close()

    return {"status": "ok", "tables": results, "databricks_sync": databricks_sync}
