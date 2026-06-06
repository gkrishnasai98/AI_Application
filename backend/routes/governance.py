"""AI Governance REST endpoints."""

from fastapi import APIRouter, Depends

from auth import AuthUser, require_auth
from db.query_engine import get_query_engine

router = APIRouter(prefix="/api/governance", tags=["governance"])


@router.get("/summary")
async def governance_summary(user: AuthUser = Depends(require_auth)):
    """Summary card metrics for the governance dashboard."""
    engine = get_query_engine()

    claude = engine.execute(
        """
        SELECT
            COALESCE(SUM(estimated_cost), 0) AS total_spend,
            COALESCE(SUM(total_tokens), 0) AS total_tokens,
            COUNT(*) AS total_sessions,
            SUM(CASE WHEN risk_tier = 'high' THEN 1 ELSE 0 END) AS high_risk_sessions,
            SUM(CASE WHEN mcp_server IS NOT NULL THEN 1 ELSE 0 END) AS mcp_calls,
            SUM(CASE WHEN permission_required THEN 1 ELSE 0 END) AS permission_requests,
            SUM(cache_read_input_tokens) AS total_cache_read_tokens,
            SUM(cache_creation_input_tokens) AS total_cache_creation_tokens
        FROM claude_usage_events
        """
    )

    openai_spend = engine.execute(
        """
        SELECT
            COALESCE(SUM(cost_usd), 0) AS total_spend,
            COALESCE(SUM(total_tokens), 0) AS total_tokens,
            COALESCE(SUM(requests), 0) AS total_requests
        FROM openai_usage
        """
    )

    policy = engine.execute(
        """
        SELECT
            COUNT(*) AS total_events,
            SUM(CASE WHEN policy_result = 'violation' THEN 1 ELSE 0 END) AS violations,
            SUM(CASE WHEN severity = 'critical' THEN 1 ELSE 0 END) AS critical_count
        FROM ai_policy_events
        """
    )

    approvals = engine.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN approval_status = 'approved' THEN 1 ELSE 0 END) AS approved,
            SUM(CASE WHEN approval_status = 'denied' THEN 1 ELSE 0 END) AS denied,
            SUM(CASE WHEN approval_status = 'pending' THEN 1 ELSE 0 END) AS pending
        FROM ai_approval_events
        """
    )

    sensitive = engine.execute(
        """
        SELECT
            SUM(CASE WHEN sensitive_data_detected THEN 1 ELSE 0 END) AS findings,
            SUM(CASE WHEN blocked THEN 1 ELSE 0 END) AS blocked
        FROM ai_prompt_audit
        """
    )

    c = claude[0] if claude else {}
    o = openai_spend[0] if openai_spend else {}
    p = policy[0] if policy else {}
    a = approvals[0] if approvals else {}
    s = sensitive[0] if sensitive else {}

    def _int(v) -> int:
        return int(v) if v is not None else 0

    def _float(v) -> float:
        return float(v) if v is not None else 0.0

    cache_savings = 0.0
    if c.get("total_cache_read_tokens"):
        cache_savings = _float(c["total_cache_read_tokens"]) * 0.003 / 1000

    total_spend = _float(c.get("total_spend")) + _float(o.get("total_spend"))
    total_sessions = _int(c.get("total_sessions")) + _int(o.get("total_requests"))

    return {
        "total_ai_spend": total_spend,
        "total_sessions": total_sessions,
        "high_risk_sessions": _int(c.get("high_risk_sessions")),
        "policy_violations": _int(p.get("violations")),
        "critical_violations": _int(p.get("critical_count")),
        "approvals_required": _int(a.get("total")),
        "approvals_denied": _int(a.get("denied")),
        "sensitive_data_findings": _int(s.get("findings")),
        "mcp_tool_calls": _int(c.get("mcp_calls")),
        "cache_savings_usd": round(cache_savings, 4),
    }


@router.get("/use-cases")
async def governance_use_cases(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT use_case_id, use_case_name, owner, business_unit,
               risk_tier, data_classification, approved_models,
               allowed_tools, human_approval_required, status
        FROM ai_use_case_registry
        ORDER BY risk_tier DESC, use_case_name
        """
    )


@router.get("/policy-events")
async def governance_policy_events(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT event_id, timestamp, user_email, tool, model,
               use_case, risk_tier, policy_name, policy_result,
               severity, reason, remediation_status
        FROM ai_policy_events
        ORDER BY timestamp DESC
        LIMIT 50
        """
    )


@router.get("/approval-events")
async def governance_approval_events(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT approval_id, timestamp, user_email, session_id,
               action_type, tool_name, command_summary,
               approval_status, approver, risk_tier
        FROM ai_approval_events
        ORDER BY timestamp DESC
        LIMIT 50
        """
    )


@router.get("/claude-usage")
async def governance_claude_usage(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT event_id, timestamp, user_email, team, repo, model,
               input_tokens, output_tokens, cache_read_input_tokens,
               estimated_cost, tool_call_count, mcp_server,
               command_type, risk_tier, use_case, outcome
        FROM claude_usage_events
        ORDER BY timestamp DESC
        LIMIT 50
        """
    )


@router.get("/model-inventory")
async def governance_model_inventory(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT model_id, provider, model_name, model_tier,
               approved_for_use, approved_use_cases, retention_policy,
               cost_per_1k_input_tokens, cost_per_1k_output_tokens
        FROM ai_model_inventory
        ORDER BY provider, model_name
        """
    )


@router.get("/blocked-prompts")
async def governance_blocked_prompts(user: AuthUser = Depends(require_auth)):
    """Blocked/restricted prompts from guardrail enforcement."""
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT audit_id, timestamp, user_email, prompt_preview,
               sensitive_data_types AS block_type, reason, blocked
        FROM ai_prompt_audit
        WHERE blocked = TRUE
        ORDER BY timestamp DESC
        LIMIT 50
        """
    )
