"""Derive governance data from real OpenAI/Langfuse telemetry.

Populates governance tables (model inventory, use cases, policy events)
from actual usage data so the Governance page reflects real activity.
"""

from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from db.query_engine import get_query_engine

logger = logging.getLogger(__name__)

# Model -> (provider, tier, risk_tier, use_case_id, cost_per_1k_input, cost_per_1k_output)
MODEL_REGISTRY = {
    "gpt-4o": ("openai", "standard", "medium", "uc-code-assist", 0.005, 0.015),
    "gpt-4o-mini": ("openai", "economy", "low", "uc-code-assist", 0.00015, 0.0006),
    "gpt-4-turbo": ("openai", "premium", "medium", "uc-code-review", 0.01, 0.03),
    "gpt-4": ("openai", "premium", "medium", "uc-code-review", 0.03, 0.06),
    "gpt-3.5-turbo": ("openai", "economy", "low", "uc-code-assist", 0.0005, 0.0015),
    "o3-mini": ("openai", "premium", "medium", "uc-reasoning", 0.0011, 0.0044),
    "o3": ("openai", "premium", "high", "uc-reasoning", 0.01, 0.04),
    "o1": ("openai", "premium", "high", "uc-reasoning", 0.015, 0.06),
    "o1-mini": ("openai", "standard", "medium", "uc-reasoning", 0.003, 0.012),
    "text-embedding-3-small": ("openai", "economy", "low", "uc-embeddings", 0.00002, 0.0),
    "text-embedding-3-large": ("openai", "standard", "low", "uc-embeddings", 0.00013, 0.0),
}

USE_CASE_DEFINITIONS = {
    "uc-code-assist": ("Code Assistance", "low", "internal", "gpt-4o,gpt-4o-mini,gpt-3.5-turbo", "cursor,copilot,chat"),
    "uc-code-review": ("AI Code Review", "medium", "internal", "gpt-4o,gpt-4-turbo,gpt-4", "chat,agents"),
    "uc-reasoning": ("Complex Reasoning & Analysis", "medium", "confidential", "o3-mini,o3,o1,o1-mini", "chat,agents"),
    "uc-embeddings": ("Embeddings & Search", "low", "internal", "text-embedding-3-small,text-embedding-3-large", "search,rag"),
}

BUDGET_THRESHOLD_DAILY_USD = 5.0
HIGH_TOKEN_THRESHOLD = 50000


def _model_key(model_name: str) -> str:
    """Normalize model name to match registry keys."""
    if not model_name:
        return "unknown"
    name = model_name.lower().strip()
    for key in MODEL_REGISTRY:
        if key in name or name.startswith(key.split("-")[0]):
            return key
    return name


def derive_governance_from_telemetry() -> dict[str, Any]:
    """Derive governance tables from real OpenAI + Langfuse data."""
    from config import get_settings
    engine = get_query_engine()
    results: dict[str, Any] = {}

    settings = get_settings()
    if not settings.demo_mode:
        # Clear all mock/seed governance data so only real-derived data shows
        for tbl in ["claude_usage_events", "ai_use_case_registry", "ai_model_inventory",
                    "ai_policy_events", "ai_approval_events", "ai_prompt_audit"]:
            engine.clear_table(tbl)
        results["cleared_mock_tables"] = 6

    # 1. Populate model inventory from distinct models in openai_usage
    models_seen = engine.execute(
        "SELECT DISTINCT model FROM openai_usage WHERE model IS NOT NULL AND model != 'unknown'"
    )
    if models_seen:
        model_rows = []
        for row in models_seen:
            model_name = row["model"]
            key = _model_key(model_name)
            info = MODEL_REGISTRY.get(key, ("openai", "standard", "low", "uc-code-assist", 0.005, 0.015))
            model_id = f"model-{hashlib.md5(model_name.encode()).hexdigest()[:8]}"
            model_rows.append((
                model_id, info[0], model_name, info[1], True,
                info[3], "90d", info[4], info[5],
            ))
        if model_rows:
            engine.execute_many(
                "INSERT INTO ai_model_inventory (model_id, provider, model_name, model_tier, approved_for_use, approved_use_cases, retention_policy, cost_per_1k_input_tokens, cost_per_1k_output_tokens) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                model_rows,
            )
        results["ai_model_inventory"] = len(model_rows)

    # 2. Populate use case registry
    uc_rows = []
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    for uc_id, (name, risk, classification, models, tools) in USE_CASE_DEFINITIONS.items():
        uc_rows.append((
            uc_id, name, "platform-team", "Engineering",
            risk, classification, models, tools,
            risk == "high", "active", now, now,
        ))
    if uc_rows:
        engine.execute_many(
            "INSERT INTO ai_use_case_registry (use_case_id, use_case_name, owner, business_unit, risk_tier, data_classification, approved_models, allowed_tools, human_approval_required, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            uc_rows,
        )
    results["ai_use_case_registry"] = len(uc_rows)

    # 3. Generate policy events from real usage patterns
    policy_rows = []

    # 3a. Budget threshold exceeded (daily cost > threshold)
    high_cost_days = engine.execute(f"""
        SELECT usage_date, SUM(cost_usd) AS daily_cost, openai_user
        FROM openai_usage
        GROUP BY usage_date, openai_user
        HAVING SUM(cost_usd) > {BUDGET_THRESHOLD_DAILY_USD}
    """)
    for row in high_cost_days:
        policy_rows.append((
            f"pol-budget-{hashlib.md5(f'{row["usage_date"]}-{row["openai_user"]}'.encode()).hexdigest()[:12]}",
            f"{row['usage_date']} 12:00:00" if row.get("usage_date") else datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            row.get("openai_user", "unknown"),
            "openai",
            "gpt-4o",
            "uc-code-assist",
            "medium",
            "budget-threshold-exceeded",
            "warning",
            "medium",
            f"Daily spend ${float(row['daily_cost']):.2f} exceeds threshold ${BUDGET_THRESHOLD_DAILY_USD:.2f}",
            "acknowledged",
        ))

    # 3b. High token usage in single day/model combo
    high_token_rows = engine.execute(f"""
        SELECT usage_date, model, openai_user, SUM(total_tokens) AS tokens
        FROM openai_usage
        GROUP BY usage_date, model, openai_user
        HAVING SUM(total_tokens) > {HIGH_TOKEN_THRESHOLD}
    """)
    for row in high_token_rows:
        policy_rows.append((
            f"pol-tokens-{hashlib.md5(f'{row["usage_date"]}-{row["model"]}-{row["openai_user"]}'.encode()).hexdigest()[:12]}",
            f"{row['usage_date']} 14:00:00" if row.get("usage_date") else datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            row.get("openai_user", "unknown"),
            "openai",
            row.get("model", "unknown"),
            "uc-code-assist",
            "low",
            "rate-limit-exceeded",
            "warning",
            "low",
            f"Token usage {int(row['tokens']):,} exceeds threshold {HIGH_TOKEN_THRESHOLD:,} in single day",
            "acknowledged",
        ))

    # Write policy events
    if policy_rows:
        engine.execute_many(
            "INSERT INTO ai_policy_events (event_id, timestamp, user_email, tool, model, use_case, risk_tier, policy_name, policy_result, severity, reason, remediation_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            policy_rows,
        )
    results["ai_policy_events"] = len(policy_rows)

    return {"status": "ok", "derived": results}
