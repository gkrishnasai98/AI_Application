---
name: openai-usage
description: >
  SQL guidance for OpenAI API token usage, cost analysis, and model performance.
  Use when the user asks about OpenAI tokens, costs, budgets, model efficiency,
  or daily/weekly spending trends.
  Do NOT use for Cursor IDE sessions, GitHub commits, governance, or identity.
metadata:
  dashboard_types: "analytics,monitoring"
  triggers: "openai,tokens,cost,spend,budget,model,gpt,o1,o3,api usage,token consumption,cost efficiency"
---

## Dashboard Overview

Tracks OpenAI API consumption across all models (GPT-4o, GPT-4o-mini, o1, o3, etc.). Data comes from the OpenAI Usage API and is ingested daily. Covers token counts, cost in USD, request volumes, and per-model efficiency. Used by engineering leads and finance to monitor AI spend and optimize model selection.

## Metric Definitions

### Token Consumption
- **Definition:** Total input (prompt) + output (completion) tokens consumed across all OpenAI API calls.
- **Tables:** `openai_usage`, `v_llm_token_summary`, `m_tokens_daily`, `m_tokens_weekly`
- **Grain:** Per model, per day

### Cost (USD)
- **Definition:** Estimated dollar cost of OpenAI API usage based on model pricing.
- **Tables:** `openai_usage`, `v_daily_cost_summary`, `m_cost_daily`, `m_cost_weekly`
- **Grain:** Per model, per day

### Request Count
- **Definition:** Number of individual API calls made to OpenAI.
- **Tables:** `openai_usage`
- **Grain:** Per model, per day

### Cost Efficiency
- **Definition:** Cost per 1,000 tokens — lower is better.
- **Tables:** `v_model_performance`, `m_cost_daily`
- **Formula:** `SUM(cost_usd) / SUM(total_tokens) * 1000`

### Budget Utilization
- **Definition:** Percentage of daily token budget consumed.
- **Tables:** `m_cost_daily`
- **Formula:** `SUM(total_tokens) / daily_budget * 100`

## Rules

- **Source filter:** When using `v_llm_token_summary`, always filter `source = 'openai'` to exclude Cursor data.
- **Date filters:** Always include date range filters for time-scoped questions (e.g. `WHERE usage_date >= CURRENT_DATE - INTERVAL '30 days'`).
- **User context:** When the user says "my usage" or "I", query ALL data without user filters — the data represents the user's org.
- **Do NOT ask** the user for their user ID — just query totals.
- **Prefer aggregates:** Use `m_cost_daily` or `m_tokens_daily` for most questions — they are pre-computed and fast.
- **Model names** are lowercase strings like `gpt-4o`, `gpt-4o-mini`, `o1-preview`, `o3-mini`.
- **cost_usd** is already in US dollars — do not divide or multiply.

## Table Selection Guide

- **"How much did I spend?"** → `m_cost_daily` or `v_daily_cost_summary`
- **"Token usage trend?"** → `m_tokens_daily` or `m_tokens_weekly`
- **"Which model is cheapest?"** → `v_model_performance`
- **"Cost breakdown by model?"** → `v_cost_breakdown` filtered to `source = 'openai'`
- **"Week over week comparison?"** → `v_weekly_trends` or `m_cost_weekly`
- **"Budget status?"** → `m_cost_daily` (budget_utilization_pct)
- **"Latency/performance?"** → `m_performance_daily` or `m_performance_hourly`

## Related Metrics

- Cursor IDE tokens appear in `v_llm_token_summary` with `source = 'cursor'`
- Agent (Langfuse) tokens appear in `v_cost_breakdown` with `source = 'agent'`
- Cross-tool totals are in `v_daily_cost_summary` and `v_weekly_trends`
