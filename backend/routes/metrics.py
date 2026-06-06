"""Metrics REST endpoints for dashboard cards."""

from fastapi import APIRouter, Depends

from auth import AuthUser, require_auth
from db.query_engine import get_query_engine

router = APIRouter(prefix="/api/metrics", tags=["metrics"])


@router.get("/summary")
async def metrics_summary(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()

    openai = engine.execute(
        """
        SELECT
            COALESCE(SUM(total_tokens), 0) AS total_tokens,
            COALESCE(SUM(cost_usd), 0) AS total_cost,
            COALESCE(SUM(requests), 0) AS total_requests
        FROM openai_usage
        """
    )
    github = engine.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM github_commits) AS commits,
            (SELECT COUNT(*) FROM github_pull_requests) AS pull_requests,
            (SELECT COUNT(*) FROM github_repos) AS repos
        """
    )
    cursor = engine.execute(
        """
        SELECT COALESCE(SUM(tokens_estimated), 0) AS tokens, COUNT(*) AS sessions
        FROM cursor_sessions
        """
    )
    agent = engine.execute(
        """
        SELECT COALESCE(SUM(total_tokens), 0) AS tokens, COALESCE(SUM(cost_usd), 0) AS cost
        FROM langfuse_traces
        """
    )
    budget = engine.execute(
        """
        SELECT COALESCE(SUM(total_tokens), 0) AS used_today
        FROM langfuse_traces
        WHERE timestamp >= CURRENT_DATE
        """
    )

    return {
        "openai": openai[0] if openai else {},
        "github": github[0] if github else {},
        "cursor": cursor[0] if cursor else {},
        "agent": agent[0] if agent else {},
        "budget_used_today": budget[0]["used_today"] if budget else 0,
    }


@router.get("/openai/by-model")
async def openai_by_model(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT model, SUM(total_tokens) AS tokens, SUM(cost_usd) AS cost
        FROM openai_usage
        GROUP BY model
        ORDER BY tokens DESC
        """
    )


@router.get("/devex/leaders")
async def devex_leaders(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT * FROM v_devex_summary
        ORDER BY total_commits DESC
        LIMIT 10
        """
    )


@router.get("/cost/daily")
async def cost_daily(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT period_start, source, model, user_identifier,
               total_cost_usd, avg_cost_per_request, cost_per_1k_tokens,
               budget_utilization_pct, request_count
        FROM m_cost_daily
        ORDER BY period_start DESC
        LIMIT 90
        """
    )


@router.get("/cost/by-model")
async def cost_by_model(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT model, source,
               SUM(total_cost_usd) AS total_cost,
               SUM(request_count) AS total_requests,
               AVG(cost_per_1k_tokens) AS avg_cost_per_1k_tokens
        FROM m_cost_daily
        GROUP BY model, source
        ORDER BY total_cost DESC
        """
    )


@router.get("/tokens/daily")
async def tokens_daily(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT period_start, source, model,
               total_tokens, input_tokens, output_tokens,
               avg_tokens_per_request, input_output_ratio
        FROM m_tokens_daily
        ORDER BY period_start DESC
        LIMIT 90
        """
    )


@router.get("/performance/daily")
async def performance_daily(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT period_start, model,
               avg_latency_ms, p95_latency_ms, max_latency_ms,
               total_requests, requests_per_minute, tool_call_rate
        FROM m_performance_daily
        ORDER BY period_start DESC
        LIMIT 90
        """
    )


@router.get("/devex/weekly")
async def devex_weekly(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT period_start, author_login,
               commits, prs_opened, prs_merged,
               avg_pr_cycle_hours, avg_lines_per_commit
        FROM m_devex_weekly
        ORDER BY period_start DESC
        LIMIT 30
        """
    )


@router.get("/adoption/weekly")
async def adoption_weekly(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT period_start, active_users, new_users,
               openai_users, cursor_users, github_users, agent_users,
               avg_sessions_per_user, tool_adoption_rate_pct
        FROM m_adoption_weekly
        ORDER BY period_start DESC
        LIMIT 30
        """
    )


@router.get("/claude/daily")
async def claude_daily(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT period_start, model, team, use_case,
               total_tokens, input_tokens, output_tokens,
               cache_creation_tokens, cache_read_tokens,
               total_cost_usd, session_count, mcp_calls,
               permission_requests, error_count
        FROM m_claude_usage_daily
        ORDER BY period_start DESC
        LIMIT 90
        """
    )


@router.get("/governance/daily")
async def governance_daily(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT period_start, provider, model, team, use_case, risk_tier,
               total_tokens, total_cost_usd, session_count,
               policy_violations, high_risk_sessions
        FROM m_governance_daily
        ORDER BY period_start DESC
        LIMIT 90
        """
    )
