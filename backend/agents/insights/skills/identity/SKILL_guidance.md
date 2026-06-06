---
name: identity
description: >
  SQL guidance for cross-tool identity resolution. Maps users across OpenAI,
  Cursor, GitHub, and Langfuse using a unified identity table. Use when the user
  asks about a specific person, "who is using what", or needs a 360-degree view
  of a developer.
  Do NOT use for aggregate cost, governance, or general token usage.
metadata:
  dashboard_types: "analytics,monitoring"
  triggers: "user,identity,who,developer,360 view,cross-tool,adoption,person,team member"
---

## Dashboard Overview

Provides cross-tool identity resolution — mapping a single developer across GitHub (login/email), OpenAI (user ID), Cursor (user ID), and agent interactions (Langfuse user_id). Enables 360-degree views of individual developer activity across all tracked tools.

## Metric Definitions

### Unified Identity
- **Definition:** A canonical record linking a single person across all tools.
- **Tables:** `unified_users`
- **Key:** `canonical_id`

### Cross-Tool Metrics
- **Definition:** Aggregated usage per person across OpenAI, Cursor, GitHub, and agents.
- **Tables:** `v_cross_tool_metrics`
- **Joins:** Automatically joins openai_usage, cursor_sessions, github_commits, langfuse_traces by user mappings.

### Tool Adoption
- **Definition:** Which tools each developer actively uses (boolean flags + counts).
- **Tables:** `v_tool_adoption`

## Rules

- **Always try resolve first:** When the user asks about a person, use `unified_users` with ILIKE to fuzzy match by any identifier (login, email, name).
- **canonical_id** is the primary key linking all tool identities.
- **Joins are pre-built** in `v_cross_tool_metrics` — do not manually join raw tables for per-user summaries.
- **ILIKE for search:** Use `ILIKE '%name%'` for flexible matching across all identifier columns.
- **Tool adoption** flags are booleans: `uses_openai`, `uses_cursor`, `uses_github`, `uses_agent`.

## Table Selection Guide

- **"Who is this person?"** → `unified_users` with ILIKE on all columns
- **"Show me their full usage"** → `v_cross_tool_metrics` filtered by canonical_id or github_login
- **"Who uses the most tools?"** → `v_tool_adoption` ordered by adoption columns
- **"Which developers are active?"** → `v_cross_tool_metrics` where any metric > 0
- **"Map a GitHub login to OpenAI user"** → `unified_users`

## Related Metrics

- Per-developer commit data is in `v_devex_summary`
- Daily per-user activity timeline is in `v_user_activity_timeline`
- Agent usage by user is in `langfuse_traces` grouped by `user_id`
