"""Deterministic governance + Claude demo data seed.

Generates realistic enterprise data for governance tables and Claude
usage events so dashboards display meaningful metrics in DEMO_MODE.
"""

from __future__ import annotations

import hashlib
import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from db.query_engine import get_query_engine

SEED_RNG = random.Random(43)

# ──────────────────────────────────────────────────────────────
# Reference data
# ──────────────────────────────────────────────────────────────

TEAMS = ["platform", "backend", "frontend", "data-eng", "ml-ops", "security"]
REPOS = [
    "api-gateway", "auth-service", "billing-engine", "data-pipeline",
    "ml-platform", "web-portal", "infra-as-code", "mobile-app",
]
USERS = [
    ("krishna@company.dev", "platform"),
    ("sarah.chen@company.dev", "backend"),
    ("marcus.j@company.dev", "data-eng"),
    ("aisha.k@company.dev", "ml-ops"),
    ("james.w@company.dev", "frontend"),
    ("priya.r@company.dev", "security"),
    ("david.l@company.dev", "backend"),
    ("emily.t@company.dev", "platform"),
]

CLAUDE_MODELS = [
    "claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022",
    "claude-3-5-haiku-20241022", "claude-opus-4-20250514",
]
MODEL_PRICING = {
    "claude-sonnet-4-20250514": (0.003, 0.015),
    "claude-3-5-sonnet-20241022": (0.003, 0.015),
    "claude-3-5-haiku-20241022": (0.001, 0.005),
    "claude-opus-4-20250514": (0.015, 0.075),
}

USE_CASES = [
    ("uc-code-complete", "Code Completion", "low", "internal", "claude-sonnet-4-20250514,claude-3-5-haiku-20241022", "cursor,claude_code"),
    ("uc-code-review", "AI Code Review", "medium", "internal", "claude-sonnet-4-20250514", "claude_code"),
    ("uc-test-gen", "Test Generation", "low", "internal", "claude-sonnet-4-20250514,claude-3-5-haiku-20241022", "claude_code,cursor"),
    ("uc-doc-gen", "Documentation Generation", "low", "internal", "claude-3-5-haiku-20241022", "claude_code"),
    ("uc-data-analysis", "Data Analysis & Insights", "medium", "confidential", "claude-sonnet-4-20250514,claude-opus-4-20250514", "claude_code"),
    ("uc-finance-docs", "Financial Document Analysis", "high", "restricted", "claude-opus-4-20250514", "claude_code"),
]

MODELS_INVENTORY = [
    ("model-sonnet-4", "anthropic", "claude-sonnet-4-20250514", "standard", True, "uc-code-complete,uc-code-review,uc-test-gen,uc-data-analysis", "90d", 0.003, 0.015),
    ("model-sonnet-3.5", "anthropic", "claude-3-5-sonnet-20241022", "standard", True, "uc-code-complete,uc-code-review,uc-test-gen", "90d", 0.003, 0.015),
    ("model-haiku-3.5", "anthropic", "claude-3-5-haiku-20241022", "economy", True, "uc-code-complete,uc-test-gen,uc-doc-gen", "30d", 0.001, 0.005),
    ("model-opus-4", "anthropic", "claude-opus-4-20250514", "premium", True, "uc-data-analysis,uc-finance-docs", "180d", 0.015, 0.075),
    ("model-gpt4o", "openai", "gpt-4o", "standard", True, "uc-code-complete,uc-code-review", "90d", 0.005, 0.015),
    ("model-gpt4o-mini", "openai", "gpt-4o-mini", "economy", True, "uc-code-complete,uc-doc-gen", "30d", 0.00015, 0.0006),
    ("model-o3-mini", "openai", "o3-mini", "premium", True, "uc-data-analysis", "90d", 0.0011, 0.0044),
    ("model-gemini-2", "google", "gemini-2.5-flash", "economy", False, "", "30d", 0.00015, 0.001),
]

POLICY_NAMES = [
    "sensitive-data-in-prompt", "unauthorized-model-use", "high-risk-without-approval",
    "rate-limit-exceeded", "pii-detected", "data-classification-mismatch",
    "unapproved-tool-access", "budget-threshold-exceeded",
]
SEVERITIES = ["critical", "high", "medium", "low"]

MCP_SERVERS = ["github-mcp", "jira-mcp", "databricks-mcp", "slack-mcp", None]
COMMAND_TYPES = ["edit", "create", "read", "shell", "mcp_call", "search"]
OUTCOMES = ["success", "success", "success", "error", "partial"]


def _ts(days_ago: int, hour: int = 10) -> str:
    dt = datetime.now(timezone.utc) - timedelta(days=days_ago, hours=-hour)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _generate_claude_events(count: int = 80) -> list[tuple]:
    rows = []
    for i in range(count):
        user_email, team = SEED_RNG.choice(USERS)
        model = SEED_RNG.choice(CLAUDE_MODELS)
        pricing = MODEL_PRICING[model]
        input_tok = SEED_RNG.randint(200, 12000)
        output_tok = SEED_RNG.randint(100, 6000)
        cache_create = SEED_RNG.randint(0, 3000) if SEED_RNG.random() > 0.6 else 0
        cache_read = SEED_RNG.randint(0, 8000) if SEED_RNG.random() > 0.4 else 0
        total_tok = input_tok + output_tok + cache_create + cache_read
        cost = (input_tok / 1000 * pricing[0]) + (output_tok / 1000 * pricing[1])

        uc = SEED_RNG.choice(USE_CASES)
        risk_tier = uc[2]
        mcp = SEED_RNG.choice(MCP_SERVERS)
        perm_req = risk_tier in ("high", "medium") and SEED_RNG.random() > 0.5

        rows.append((
            f"claude-evt-{uuid.UUID(int=SEED_RNG.getrandbits(128))}",
            _ts(SEED_RNG.randint(0, 29), SEED_RNG.randint(8, 19)),
            user_email.split("@")[0],
            user_email,
            team,
            SEED_RNG.choice(REPOS),
            SEED_RNG.choice(["main", "feature/auth", "fix/billing", "dev"]),
            f"PROJ-{SEED_RNG.randint(100, 999)}" if SEED_RNG.random() > 0.6 else None,
            f"sess-{uuid.UUID(int=SEED_RNG.getrandbits(128))}",
            f"trace-{uuid.UUID(int=SEED_RNG.getrandbits(128))}",
            f"span-{SEED_RNG.randint(1000, 9999)}",
            "anthropic",
            "claude_code",
            model,
            input_tok,
            output_tok,
            cache_create,
            cache_read,
            total_tok,
            round(cost, 6),
            SEED_RNG.randint(800, 25000),
            SEED_RNG.randint(0, 8),
            mcp,
            f"{mcp.replace('-mcp', '')}_tool" if mcp else None,
            SEED_RNG.choice(COMMAND_TYPES),
            perm_req,
            SEED_RNG.choice(["granted", "denied"]) if perm_req else None,
            risk_tier,
            uc[0],
            SEED_RNG.choice(OUTCOMES),
            SEED_RNG.random() < 0.05,
        ))
    return rows


def _generate_policy_events(count: int = 25) -> list[tuple]:
    rows = []
    for i in range(count):
        user_email, _ = SEED_RNG.choice(USERS)
        uc = SEED_RNG.choice(USE_CASES)
        rows.append((
            f"pol-evt-{uuid.UUID(int=SEED_RNG.getrandbits(128))}",
            _ts(SEED_RNG.randint(0, 29), SEED_RNG.randint(8, 18)),
            user_email,
            SEED_RNG.choice(["claude_code", "cursor", "copilot"]),
            SEED_RNG.choice(CLAUDE_MODELS + ["gpt-4o"]),
            uc[0],
            uc[2],
            SEED_RNG.choice(POLICY_NAMES),
            SEED_RNG.choice(["violation", "violation", "warning"]),
            SEED_RNG.choice(SEVERITIES),
            f"Detected {SEED_RNG.choice(['PII', 'API key', 'credentials', 'internal URL', 'classified data'])} in context",
            SEED_RNG.choice(["open", "resolved", "acknowledged"]),
        ))
    return rows


def _generate_approval_events(count: int = 18) -> list[tuple]:
    rows = []
    for i in range(count):
        user_email, _ = SEED_RNG.choice(USERS)
        rows.append((
            f"appr-{uuid.UUID(int=SEED_RNG.getrandbits(128))}",
            _ts(SEED_RNG.randint(0, 29), SEED_RNG.randint(8, 18)),
            user_email,
            f"sess-{uuid.UUID(int=SEED_RNG.getrandbits(128))}",
            SEED_RNG.choice(["file_write", "shell_exec", "mcp_call", "deploy"]),
            SEED_RNG.choice(["edit_file", "run_tests", "deploy_prod", "access_db", "write_secret"]),
            SEED_RNG.choice([
                "Write to production config",
                "Execute shell command: rm -rf build/",
                "Deploy to production environment",
                "Access customer database",
                "Modify secrets vault",
            ]),
            SEED_RNG.choice(["approved", "approved", "approved", "denied", "pending"]),
            SEED_RNG.choice(["manager@company.dev", "security@company.dev", "lead@company.dev", None]),
            SEED_RNG.choice(["high", "high", "critical"]),
        ))
    return rows


def _generate_prompt_audit(count: int = 12) -> list[tuple]:
    rows = []
    for i in range(count):
        user_email, _ = SEED_RNG.choice(USERS)
        sensitive = SEED_RNG.random() < 0.4
        rows.append((
            f"audit-{uuid.UUID(int=SEED_RNG.getrandbits(128))}",
            _ts(SEED_RNG.randint(0, 29), SEED_RNG.randint(8, 18)),
            user_email,
            SEED_RNG.choice(["claude_code", "cursor"]),
            SEED_RNG.choice(CLAUDE_MODELS),
            SEED_RNG.choice(USE_CASES)[0],
            hashlib.sha256(f"prompt-{i}-{SEED_RNG.randint(0, 999999)}".encode()).hexdigest()[:32],
            f"[REDACTED] ... {SEED_RNG.choice(['refactor', 'write test for', 'explain', 'fix bug in', 'generate docs for'])} ...",
            sensitive,
            "pii,credentials" if sensitive else None,
            sensitive and SEED_RNG.random() < 0.3,
            "Sensitive data detected in prompt" if sensitive else None,
        ))
    return rows


def seed_governance_data(force: bool = False) -> dict[str, Any]:
    """Seed all governance + Claude tables with deterministic demo data."""
    engine = get_query_engine()
    results: dict[str, Any] = {}

    # Use cases
    existing = engine.execute("SELECT COUNT(*) AS cnt FROM ai_use_case_registry")
    if force or existing[0]["cnt"] == 0:
        engine.clear_table("ai_use_case_registry")
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        uc_rows = []
        for uc in USE_CASES:
            uc_rows.append((uc[0], uc[1], SEED_RNG.choice(USERS)[0], SEED_RNG.choice(["Engineering", "Data Science", "Finance", "Platform"]), uc[2], uc[3], uc[4], uc[5], uc[2] == "high", "active", now, now))
        engine.execute_many(
            "INSERT INTO ai_use_case_registry (use_case_id, use_case_name, owner, business_unit, risk_tier, data_classification, approved_models, allowed_tools, human_approval_required, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            uc_rows,
        )
        results["ai_use_case_registry"] = len(USE_CASES)

    # Model inventory
    existing = engine.execute("SELECT COUNT(*) AS cnt FROM ai_model_inventory")
    if force or existing[0]["cnt"] == 0:
        engine.clear_table("ai_model_inventory")
        model_rows = [tuple(m) for m in MODELS_INVENTORY]
        engine.execute_many(
            "INSERT INTO ai_model_inventory (model_id, provider, model_name, model_tier, approved_for_use, approved_use_cases, retention_policy, cost_per_1k_input_tokens, cost_per_1k_output_tokens) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            model_rows,
        )
        results["ai_model_inventory"] = len(MODELS_INVENTORY)

    # Claude usage events
    existing = engine.execute("SELECT COUNT(*) AS cnt FROM claude_usage_events")
    if force or existing[0]["cnt"] == 0:
        engine.clear_table("claude_usage_events")
        claude_rows = _generate_claude_events(80)
        cols = [
            "event_id", "timestamp", "user_id", "user_email", "team", "repo",
            "branch", "jira_ticket", "session_id", "trace_id", "span_id",
            "provider", "tool", "model", "input_tokens", "output_tokens",
            "cache_creation_input_tokens", "cache_read_input_tokens", "total_tokens",
            "estimated_cost", "latency_ms", "tool_call_count", "mcp_server",
            "mcp_tool_name", "command_type", "permission_required", "permission_decision",
            "risk_tier", "use_case", "outcome", "error_flag",
        ]
        placeholders = ", ".join(["?"] * len(cols))
        col_list = ", ".join(cols)
        engine.execute_many(
            f"INSERT INTO claude_usage_events ({col_list}) VALUES ({placeholders})",
            claude_rows,
        )
        results["claude_usage_events"] = len(claude_rows)

    # Policy events
    existing = engine.execute("SELECT COUNT(*) AS cnt FROM ai_policy_events")
    if force or existing[0]["cnt"] == 0:
        engine.clear_table("ai_policy_events")
        policy_rows = _generate_policy_events(25)
        cols = [
            "event_id", "timestamp", "user_email", "tool", "model", "use_case",
            "risk_tier", "policy_name", "policy_result", "severity", "reason",
            "remediation_status",
        ]
        placeholders = ", ".join(["?"] * len(cols))
        col_list = ", ".join(cols)
        engine.execute_many(
            f"INSERT INTO ai_policy_events ({col_list}) VALUES ({placeholders})",
            policy_rows,
        )
        results["ai_policy_events"] = len(policy_rows)

    # Approval events
    existing = engine.execute("SELECT COUNT(*) AS cnt FROM ai_approval_events")
    if force or existing[0]["cnt"] == 0:
        engine.clear_table("ai_approval_events")
        approval_rows = _generate_approval_events(18)
        cols = [
            "approval_id", "timestamp", "user_email", "session_id", "action_type",
            "tool_name", "command_summary", "approval_status", "approver", "risk_tier",
        ]
        placeholders = ", ".join(["?"] * len(cols))
        col_list = ", ".join(cols)
        engine.execute_many(
            f"INSERT INTO ai_approval_events ({col_list}) VALUES ({placeholders})",
            approval_rows,
        )
        results["ai_approval_events"] = len(approval_rows)

    # Prompt audit
    existing = engine.execute("SELECT COUNT(*) AS cnt FROM ai_prompt_audit")
    if force or existing[0]["cnt"] == 0:
        engine.clear_table("ai_prompt_audit")
        audit_rows = _generate_prompt_audit(12)
        cols = [
            "audit_id", "timestamp", "user_email", "tool", "model", "use_case",
            "prompt_hash", "prompt_preview", "sensitive_data_detected",
            "sensitive_data_types", "blocked", "reason",
        ]
        placeholders = ", ".join(["?"] * len(cols))
        col_list = ", ".join(cols)
        engine.execute_many(
            f"INSERT INTO ai_prompt_audit ({col_list}) VALUES ({placeholders})",
            audit_rows,
        )
        results["ai_prompt_audit"] = len(audit_rows)

    return {"status": "ok", "tables_seeded": results}
