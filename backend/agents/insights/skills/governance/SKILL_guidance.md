---
name: governance
description: >
  SQL guidance for AI governance metrics: policy violations, risk tiers, use case
  registry, model inventory, approval workflows, and prompt auditing. Covers
  both Claude/Anthropic telemetry and OpenAI-derived governance data.
  Use when the user asks about governance, risk, policy, compliance, approvals,
  sensitive data, or AI oversight.
  Do NOT use for general token cost, developer productivity, or identity.
metadata:
  dashboard_types: "governance,analytics"
  triggers: "governance,risk,policy,compliance,approval,sensitive data,audit,violation,use case,model inventory,high risk,claude,anthropic"
---

## Dashboard Overview

AI Governance layer providing visibility into risk management, policy enforcement, and compliance across all AI tool usage. Covers use case registration, model approval, policy violation detection, human approval workflows, and prompt auditing for sensitive data. Data is derived from real OpenAI telemetry and optionally Claude usage events.

## Metric Definitions

### Total AI Spend
- **Definition:** Combined cost across all AI providers (OpenAI + Claude).
- **Tables:** `m_governance_daily`, `openai_usage`, `claude_usage_events`
- **Measure:** `total_cost_usd`

### Policy Violations
- **Definition:** Count of detected policy breaches (critical, high, medium, low severity).
- **Tables:** `ai_policy_events`, `m_policy_events_daily`
- **Categorized by:** severity, use_case, team

### High-Risk Sessions
- **Definition:** AI sessions classified as high risk based on model, use case, or data sensitivity.
- **Tables:** `m_governance_daily`
- **Measure:** `high_risk_sessions`

### Approval Rate
- **Definition:** Ratio of approved vs denied actions requiring human approval.
- **Tables:** `ai_approval_events`, `m_approval_events_daily`
- **Measure:** `approved_count`, `denied_count`

### Cache Savings (Claude)
- **Definition:** Estimated cost saved via Claude prompt caching.
- **Tables:** `m_claude_usage_daily`
- **Formula:** `SUM(cache_read_tokens) * 0.003 / 1000`

### Use Case Coverage
- **Definition:** Number of registered and approved AI use cases.
- **Tables:** `ai_use_case_registry`

### Model Inventory
- **Definition:** Approved models with pricing and retention policies.
- **Tables:** `ai_model_inventory`

## Rules

- **risk_tier** values are: `low`, `medium`, `high`.
- **severity** values for policy events are: `critical`, `high`, `medium`, `low`.
- **policy_result** is either `violation` or `warning`.
- **approval_status** is one of: `approved`, `denied`, `pending`.
- **remediation_status** for policy events is: `open`, `in_progress`, `resolved`.
- **provider** in governance tables is `openai` or `anthropic`.
- **Derived governance:** When `DEMO_MODE=false`, governance data is derived from real OpenAI usage (models → inventory, cost thresholds → policy events).
- **Use m_governance_daily** for cost-by-risk queries — it combines both OpenAI and Claude data.
- **Risk tier derivation for OpenAI:** o3/o1 models = medium risk, gpt-4 (non-mini) = medium, everything else = low.

## Table Selection Guide

- **"Total AI spend?"** → `m_governance_daily` grouped by provider
- **"Cost by risk tier?"** → `m_governance_daily` grouped by `risk_tier`
- **"Policy violations?"** → `m_policy_events_daily` or `ai_policy_events`
- **"Pending approvals?"** → `m_approval_events_daily` or `ai_approval_events`
- **"Registered use cases?"** → `ai_use_case_registry`
- **"Approved models?"** → `ai_model_inventory`
- **"Claude cost?"** → `m_claude_usage_daily`
- **"Cache savings?"** → `m_claude_usage_daily` with cache_read_tokens
- **"High-risk sessions?"** → `m_governance_daily` where risk_tier = 'high'
- **"Sensitive data incidents?"** → `ai_prompt_audit` where sensitive_data_detected = TRUE

## Related Metrics

- OpenAI raw usage is in `openai_usage` (feeds into governance via derivation)
- Claude raw events are in `claude_usage_events`
- Cross-tool user data is in `v_cross_tool_metrics`
