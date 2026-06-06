---
name: cursor-usage
description: >
  SQL guidance for Cursor IDE session analytics — token consumption, session
  duration, model usage, and session types. Use when the user asks about Cursor
  IDE usage, coding sessions, Cursor tokens, or IDE productivity.
  Do NOT use for OpenAI API usage, GitHub commits, governance, or identity.
metadata:
  dashboard_types: "analytics,monitoring"
  triggers: "cursor,ide,session,cursor tokens,cursor usage,coding session,cursor model,composer,tab completion"
---

## Dashboard Overview

Tracks Cursor IDE session-level telemetry. Each session represents a period of IDE activity (chat, tab completion, composer). Data includes estimated tokens, model used, session duration, and session type. Used to understand IDE-driven AI consumption and compare with API-level usage.

## Metric Definitions

### Session Count
- **Definition:** Number of distinct Cursor IDE sessions.
- **Tables:** `cursor_sessions`, `v_llm_token_summary` (where source='cursor')
- **Grain:** Per model, per day

### Estimated Tokens
- **Definition:** Token estimate for each Cursor session based on model and duration.
- **Tables:** `cursor_sessions`
- **Note:** These are estimates — Cursor does not expose exact token counts in all cases.

### Session Duration
- **Definition:** How long (in minutes) each IDE session lasted.
- **Tables:** `cursor_sessions.duration_mins`

### Session Type
- **Definition:** Type of IDE interaction — chat, completion, composer, etc.
- **Tables:** `cursor_sessions.session_type`

## Rules

- **Source filter:** When using `v_llm_token_summary`, filter `source = 'cursor'` to isolate Cursor data.
- **No direct cost:** Cursor sessions do not have a `cost_usd` column — cost is tracked at the subscription level, not per-session.
- **Date column:** Use `session_date` (DATE type) for date filters.
- **Model naming:** Cursor model names follow the pattern `gpt-4o`, `claude-sonnet-4`, etc.
- **Tokens are estimates:** The `tokens_estimated` field is derived from session metadata, not exact API counts.

## Table Selection Guide

- **"How many Cursor sessions?"** → `cursor_sessions` grouped by `session_date`
- **"Which models are used in Cursor?"** → `cursor_sessions` grouped by `model_used`
- **"Cursor token usage?"** → `v_llm_token_summary` where `source = 'cursor'`
- **"Session duration trends?"** → `cursor_sessions` with `AVG(duration_mins)`
- **"Cursor vs OpenAI comparison?"** → `v_daily_cost_summary` (has both cursor_tokens and openai_tokens)

## Related Metrics

- OpenAI API tokens are in `openai_usage` (separate from Cursor IDE tokens)
- Combined view of all sources is in `v_daily_cost_summary`
- Cross-tool per-user data is in `v_cross_tool_metrics`
