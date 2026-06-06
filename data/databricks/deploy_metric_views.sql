-- Databricks Metric Views with YAML measures, dimensions, comments, and synonyms
-- These enable AI assistants (Genie, agents) to understand the data semantically
-- Placeholders: {{catalog}} and {{schema}} are replaced at deploy time

USE CATALOG {{catalog}};
USE SCHEMA {{schema}};

-- ============================================================
-- SOURCE VIEWS (union all grains per category with grain column)
-- ============================================================

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.cost_metrics_source AS
SELECT 'hourly' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, source, model, user_identifier, total_cost_usd, avg_cost_per_request, cost_per_1k_tokens, budget_utilization_pct, request_count FROM {{catalog}}.{{schema}}.m_cost_hourly
UNION ALL
SELECT 'daily' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, source, model, user_identifier, total_cost_usd, avg_cost_per_request, cost_per_1k_tokens, budget_utilization_pct, request_count FROM {{catalog}}.{{schema}}.m_cost_daily
UNION ALL
SELECT 'weekly' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, source, model, user_identifier, total_cost_usd, avg_cost_per_request, cost_per_1k_tokens, budget_utilization_pct, request_count FROM {{catalog}}.{{schema}}.m_cost_weekly;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.token_metrics_source AS
SELECT 'hourly' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, source, model, total_tokens, input_tokens, output_tokens, avg_tokens_per_request, input_output_ratio, token_growth_rate_pct FROM {{catalog}}.{{schema}}.m_tokens_hourly
UNION ALL
SELECT 'daily' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, source, model, total_tokens, input_tokens, output_tokens, avg_tokens_per_request, input_output_ratio, token_growth_rate_pct FROM {{catalog}}.{{schema}}.m_tokens_daily
UNION ALL
SELECT 'weekly' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, source, model, total_tokens, input_tokens, output_tokens, avg_tokens_per_request, input_output_ratio, token_growth_rate_pct FROM {{catalog}}.{{schema}}.m_tokens_weekly;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.performance_metrics_source AS
SELECT 'hourly' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, model, avg_latency_ms, p95_latency_ms, max_latency_ms, total_requests, requests_per_minute, tool_call_rate FROM {{catalog}}.{{schema}}.m_performance_hourly
UNION ALL
SELECT 'daily' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, model, avg_latency_ms, p95_latency_ms, max_latency_ms, total_requests, requests_per_minute, tool_call_rate FROM {{catalog}}.{{schema}}.m_performance_daily
UNION ALL
SELECT 'weekly' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, model, avg_latency_ms, p95_latency_ms, max_latency_ms, total_requests, requests_per_minute, tool_call_rate FROM {{catalog}}.{{schema}}.m_performance_weekly;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.devex_metrics_source AS
SELECT 'daily' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, author_login, commits, prs_opened, prs_merged, avg_pr_cycle_hours, avg_lines_per_commit, review_turnaround_hours FROM {{catalog}}.{{schema}}.m_devex_daily
UNION ALL
SELECT 'weekly' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, author_login, commits, prs_opened, prs_merged, avg_pr_cycle_hours, avg_lines_per_commit, review_turnaround_hours FROM {{catalog}}.{{schema}}.m_devex_weekly;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.adoption_metrics_source AS
SELECT 'daily' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, active_users, new_users, openai_users, cursor_users, github_users, agent_users, avg_sessions_per_user, tool_adoption_rate_pct FROM {{catalog}}.{{schema}}.m_adoption_daily
UNION ALL
SELECT 'weekly' AS grain, CAST(period_start AS TIMESTAMP) AS period_start, active_users, new_users, openai_users, cursor_users, github_users, agent_users, avg_sessions_per_user, tool_adoption_rate_pct FROM {{catalog}}.{{schema}}.m_adoption_weekly;

-- ============================================================
-- METRIC VIEWS
-- ============================================================

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.cost_metric_view

WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1

source: {{catalog}}.{{schema}}.cost_metrics_source

comment: "AI platform cost analytics. Three grains via grain column: 'hourly' (per-hour totals), 'daily' (per-day totals), 'weekly' (per-week totals). Covers OpenAI API, Cursor IDE, and agent interaction costs. Always filter by grain to get the correct time resolution."

dimensions:
  - name: grain
    expr: grain
    comment: "'hourly' = per-hour totals, 'daily' = per-day totals, 'weekly' = per-week totals. Always filter to select desired time resolution."
    synonyms:
      - time grain
      - granularity
      - time resolution
      - aggregation level
      - period type
  - name: period_start
    expr: period_start
    comment: "Start of the time bucket (hour/day/week depending on grain)."
    synonyms:
      - date
      - time
      - period
      - timestamp
      - day
      - week
  - name: period_date
    expr: "CAST(period_start AS DATE)"
    comment: "Calendar date of the period start."
    synonyms:
      - date
      - calendar date
      - day
  - name: period_week
    expr: "DATE_TRUNC('WEEK', period_start)"
    comment: "Week start (Monday-based)."
    synonyms:
      - week
      - weekly period
  - name: period_month
    expr: "DATE_TRUNC('MONTH', period_start)"
    comment: "First day of the month."
    synonyms:
      - month
      - monthly period
  - name: source
    expr: source
    comment: "Platform source: 'openai' (API calls), 'cursor' (IDE usage), 'agent' (orchestrated interactions)."
    synonyms:
      - platform
      - tool
      - service
      - provider
  - name: model
    expr: model
    comment: "AI model name (e.g., gpt-4o-2024-08-06, claude-4-5-sonnet, fiercefalcon)."
    synonyms:
      - ai model
      - llm model
      - model name
      - model version
  - name: user_identifier
    expr: user_identifier
    comment: "User email or login. Identifies who incurred the cost."
    synonyms:
      - user
      - developer
      - email
      - user email
      - who

measures:
  - name: total_cost
    expr: "COALESCE(SUM(total_cost_usd), 0)"
    comment: "Total spend in USD across all matching rows."
    synonyms:
      - cost
      - spend
      - total spend
      - money spent
      - dollars spent
      - total cost usd
      - how much
  - name: avg_cost_per_request
    expr: "COALESCE(AVG(avg_cost_per_request), 0)"
    comment: "Average cost per API call/request."
    synonyms:
      - cost per request
      - cost per call
      - request cost
      - per request cost
  - name: avg_cost_per_1k_tokens
    expr: "COALESCE(AVG(cost_per_1k_tokens), 0)"
    comment: "Cost efficiency — average cost per 1000 tokens consumed."
    synonyms:
      - cost per 1k tokens
      - token cost
      - cost efficiency
      - cost per thousand tokens
      - price per token
  - name: avg_budget_utilization
    expr: "COALESCE(AVG(budget_utilization_pct), 0)"
    comment: "Average percentage of daily token budget consumed."
    synonyms:
      - budget utilization
      - budget usage
      - budget percent
      - how much budget used
      - budget consumption
  - name: total_requests
    expr: "COALESCE(SUM(request_count), 0)"
    comment: "Total number of API requests/calls."
    synonyms:
      - requests
      - request count
      - api calls
      - call count
      - number of requests
      - how many requests
$$;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.token_metric_view

WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1

source: {{catalog}}.{{schema}}.token_metrics_source

comment: "AI platform token consumption analytics. Three grains: 'hourly', 'daily', 'weekly'. Tracks input (prompt) and output (completion) tokens across OpenAI, Cursor, and agent sources. Use to understand token volume, efficiency, and growth trends."

dimensions:
  - name: grain
    expr: grain
    comment: "'hourly' = per-hour, 'daily' = per-day, 'weekly' = per-week. Always filter to desired resolution."
    synonyms:
      - time grain
      - granularity
      - time resolution
      - aggregation level
  - name: period_start
    expr: period_start
    comment: "Start of the time bucket."
    synonyms:
      - date
      - time
      - period
      - timestamp
      - day
      - week
  - name: period_date
    expr: "CAST(period_start AS DATE)"
    comment: "Calendar date."
    synonyms:
      - date
      - calendar date
      - day
  - name: period_week
    expr: "DATE_TRUNC('WEEK', period_start)"
    comment: "Week start (Monday-based)."
    synonyms:
      - week
      - weekly period
  - name: period_month
    expr: "DATE_TRUNC('MONTH', period_start)"
    comment: "First day of the month."
    synonyms:
      - month
      - monthly period
  - name: source
    expr: source
    comment: "Platform source: 'openai', 'cursor', or 'agent'."
    synonyms:
      - platform
      - tool
      - service
      - provider
  - name: model
    expr: model
    comment: "AI model name (e.g., gpt-4o, claude-4-5-sonnet)."
    synonyms:
      - ai model
      - llm model
      - model name
      - model version

measures:
  - name: total_tokens_consumed
    expr: "COALESCE(SUM(total_tokens), 0)"
    comment: "Total tokens consumed (input + output combined)."
    synonyms:
      - total tokens
      - tokens consumed
      - all tokens
      - tokens used
      - token consumption
      - how many tokens
  - name: total_input_tokens
    expr: "COALESCE(SUM(input_tokens), 0)"
    comment: "Total input/prompt tokens sent to the model."
    synonyms:
      - input tokens
      - prompt tokens
      - tokens sent
      - tokens in
  - name: total_output_tokens
    expr: "COALESCE(SUM(output_tokens), 0)"
    comment: "Total output/completion tokens generated by the model."
    synonyms:
      - output tokens
      - completion tokens
      - tokens generated
      - tokens out
      - response tokens
  - name: avg_tokens_per_request
    expr: "COALESCE(AVG(avg_tokens_per_request), 0)"
    comment: "Average tokens consumed per API request."
    synonyms:
      - tokens per request
      - average token usage
      - token efficiency
      - request size
  - name: avg_input_output_ratio
    expr: "COALESCE(AVG(input_output_ratio), 0)"
    comment: "Ratio of input to output tokens. High = verbose prompts; low = verbose completions."
    synonyms:
      - input output ratio
      - prompt completion ratio
      - io ratio
      - prompt vs completion
  - name: avg_token_growth_rate
    expr: "COALESCE(AVG(token_growth_rate_pct), 0)"
    comment: "Percentage change in token usage from prior period."
    synonyms:
      - growth rate
      - token growth
      - usage trend
      - change percentage
$$;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.performance_metric_view

WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1

source: {{catalog}}.{{schema}}.performance_metrics_source

comment: "AI agent performance analytics — latency, throughput, and tool usage. Three grains: 'hourly', 'daily', 'weekly'. Measures response time (P50, P95, max), request throughput (requests per minute), and tool call adoption rate."

dimensions:
  - name: grain
    expr: grain
    comment: "'hourly' = per-hour, 'daily' = per-day, 'weekly' = per-week. Always filter to desired resolution."
    synonyms:
      - time grain
      - granularity
      - time resolution
      - aggregation level
  - name: period_start
    expr: period_start
    comment: "Start of the time bucket."
    synonyms:
      - date
      - time
      - period
      - timestamp
      - day
  - name: period_date
    expr: "CAST(period_start AS DATE)"
    comment: "Calendar date."
    synonyms:
      - date
      - calendar date
      - day
  - name: period_week
    expr: "DATE_TRUNC('WEEK', period_start)"
    comment: "Week start."
    synonyms:
      - week
      - weekly period
  - name: model
    expr: model
    comment: "AI model used for the agent interaction (e.g., gpt-4o, claude-4-5-sonnet)."
    synonyms:
      - ai model
      - llm model
      - model name
      - agent model

measures:
  - name: avg_latency
    expr: "COALESCE(AVG(avg_latency_ms), 0)"
    comment: "Average response latency in milliseconds."
    synonyms:
      - latency
      - response time
      - average latency
      - mean latency
      - how fast
      - speed
  - name: p95_latency
    expr: "COALESCE(AVG(p95_latency_ms), 0)"
    comment: "95th percentile latency in milliseconds — worst-case for most users."
    synonyms:
      - p95
      - 95th percentile
      - tail latency
      - worst case latency
      - slow requests
  - name: max_latency
    expr: "COALESCE(MAX(max_latency_ms), 0)"
    comment: "Maximum observed latency in milliseconds — absolute worst case."
    synonyms:
      - max latency
      - maximum response time
      - slowest request
      - worst latency
  - name: total_requests
    expr: "COALESCE(SUM(total_requests), 0)"
    comment: "Total number of agent requests/interactions."
    synonyms:
      - requests
      - request count
      - interactions
      - agent calls
      - volume
  - name: avg_requests_per_minute
    expr: "COALESCE(AVG(requests_per_minute), 0)"
    comment: "Average throughput in requests per minute."
    synonyms:
      - throughput
      - requests per minute
      - rpm
      - request rate
      - qps
  - name: avg_tool_call_rate
    expr: "COALESCE(AVG(tool_call_rate), 0)"
    comment: "Fraction of requests that invoked tool calls (0.0-1.0). Indicates agent complexity."
    synonyms:
      - tool call rate
      - tool usage
      - tool adoption
      - function calling rate
      - tool calls percentage
$$;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.devex_metric_view

WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1

source: {{catalog}}.{{schema}}.devex_metrics_source

comment: "Developer experience (DevEx) metrics — commits, PRs, cycle time, code volume. Two grains: 'daily' and 'weekly'. Measures engineering throughput and velocity per developer."

dimensions:
  - name: grain
    expr: grain
    comment: "'daily' = per-day, 'weekly' = per-week. Always filter to desired resolution."
    synonyms:
      - time grain
      - granularity
      - time resolution
      - aggregation level
  - name: period_start
    expr: period_start
    comment: "Start of the time bucket."
    synonyms:
      - date
      - time
      - period
      - timestamp
      - day
      - week
  - name: period_date
    expr: "CAST(period_start AS DATE)"
    comment: "Calendar date."
    synonyms:
      - date
      - calendar date
      - day
  - name: period_week
    expr: "DATE_TRUNC('WEEK', period_start)"
    comment: "Week start."
    synonyms:
      - week
      - weekly period
  - name: author_login
    expr: author_login
    comment: "GitHub login of the developer."
    synonyms:
      - developer
      - author
      - github user
      - user
      - contributor
      - engineer
      - who

measures:
  - name: total_commits
    expr: "COALESCE(SUM(commits), 0)"
    comment: "Total commits in the period."
    synonyms:
      - commits
      - commit count
      - code commits
      - how many commits
  - name: total_prs_opened
    expr: "COALESCE(SUM(prs_opened), 0)"
    comment: "Total pull requests created/opened."
    synonyms:
      - prs opened
      - pull requests opened
      - prs created
      - new prs
  - name: total_prs_merged
    expr: "COALESCE(SUM(prs_merged), 0)"
    comment: "Total pull requests merged (shipped code)."
    synonyms:
      - prs merged
      - merged prs
      - pull requests merged
      - shipped prs
      - code shipped
  - name: avg_pr_cycle_time
    expr: "COALESCE(AVG(avg_pr_cycle_hours), 0)"
    comment: "Average hours from PR open to merge — lower is better velocity."
    synonyms:
      - pr cycle time
      - cycle time
      - time to merge
      - merge time
      - pr lead time
      - how long to merge
  - name: avg_lines_per_commit
    expr: "COALESCE(AVG(avg_lines_per_commit), 0)"
    comment: "Average lines of code changed per commit."
    synonyms:
      - lines per commit
      - code volume
      - commit size
      - lines changed
      - loc per commit
  - name: avg_review_turnaround
    expr: "COALESCE(AVG(review_turnaround_hours), 0)"
    comment: "Average hours until first code review response."
    synonyms:
      - review turnaround
      - review time
      - time to review
      - review speed
      - review response time
$$;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.adoption_metric_view

WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1

source: {{catalog}}.{{schema}}.adoption_metrics_source

comment: "AI tool adoption and user activity metrics. Two grains: 'daily' and 'weekly'. Measures active users, tool-specific adoption (OpenAI, Cursor, GitHub, agents), and multi-tool usage rates."

dimensions:
  - name: grain
    expr: grain
    comment: "'daily' = per-day, 'weekly' = per-week. Always filter to desired resolution."
    synonyms:
      - time grain
      - granularity
      - time resolution
      - aggregation level
  - name: period_start
    expr: period_start
    comment: "Start of the time bucket."
    synonyms:
      - date
      - time
      - period
      - timestamp
      - day
      - week
  - name: period_date
    expr: "CAST(period_start AS DATE)"
    comment: "Calendar date."
    synonyms:
      - date
      - calendar date
      - day
  - name: period_week
    expr: "DATE_TRUNC('WEEK', period_start)"
    comment: "Week start."
    synonyms:
      - week
      - weekly period

measures:
  - name: total_active_users
    expr: "COALESCE(SUM(active_users), 0)"
    comment: "Total users with any AI tool activity in the period."
    synonyms:
      - active users
      - users
      - user count
      - how many users
      - dau
      - wau
  - name: total_new_users
    expr: "COALESCE(SUM(new_users), 0)"
    comment: "First-time users in this period."
    synonyms:
      - new users
      - new signups
      - first time users
      - onboarded users
  - name: total_openai_users
    expr: "COALESCE(SUM(openai_users), 0)"
    comment: "Distinct users who made OpenAI API calls."
    synonyms:
      - openai users
      - gpt users
      - openai developers
      - api users
  - name: total_cursor_users
    expr: "COALESCE(SUM(cursor_users), 0)"
    comment: "Distinct users who used Cursor IDE."
    synonyms:
      - cursor users
      - cursor developers
      - ide users
  - name: total_github_users
    expr: "COALESCE(SUM(github_users), 0)"
    comment: "Distinct users who committed code to GitHub."
    synonyms:
      - github users
      - github developers
      - committers
      - active developers
  - name: total_agent_users
    expr: "COALESCE(SUM(agent_users), 0)"
    comment: "Distinct users who interacted with AI agents (chat)."
    synonyms:
      - agent users
      - chat users
      - agent developers
      - ai chat users
  - name: avg_sessions_per_user
    expr: "COALESCE(AVG(avg_sessions_per_user), 0)"
    comment: "Average sessions/interactions per active user — measures engagement intensity."
    synonyms:
      - sessions per user
      - user engagement
      - usage intensity
      - activity per user
  - name: avg_tool_adoption_rate
    expr: "COALESCE(AVG(tool_adoption_rate_pct), 0)"
    comment: "Percentage of users using 2+ AI tools — measures multi-tool adoption."
    synonyms:
      - tool adoption rate
      - multi tool adoption
      - cross tool usage
      - platform adoption
      - how many use multiple tools
$$;

-- ============================================================
-- GOVERNANCE METRIC VIEW
-- ============================================================

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.governance_metrics_source AS
SELECT 'daily' AS grain, period_start, provider, model, team, use_case, risk_tier,
       total_tokens, total_cost_usd, session_count, policy_violations, high_risk_sessions
FROM {{catalog}}.{{schema}}.m_governance_daily
UNION ALL
SELECT 'weekly' AS grain, period_start, provider, model, team, use_case, risk_tier,
       total_tokens, total_cost_usd, session_count, policy_violations, high_risk_sessions
FROM {{catalog}}.{{schema}}.m_governance_weekly;

CREATE OR REPLACE VIEW {{catalog}}.{{schema}}.governance_metric_view
WITH METRICS LANGUAGE YAML
AS $$
name: governance_metrics
source: governance_metrics_source
description: >
  AI Governance metrics covering cost, tokens, sessions, policy violations, and risk
  by provider, model, team, use case, and risk tier. Supports daily and weekly grains.
dimensions:
  - name: grain
    expr: "grain"
    comment: "Time grain: 'daily' or 'weekly'"
  - name: period_start
    expr: "period_start"
    comment: "Start of the time period"
  - name: provider
    expr: "provider"
    comment: "AI provider (anthropic, openai, etc.)"
    synonyms:
      - vendor
      - ai provider
  - name: model
    expr: "model"
    comment: "Model used (claude-sonnet-4, gpt-4o, etc.)"
    synonyms:
      - llm
      - ai model
  - name: team
    expr: "team"
    comment: "Engineering team"
    synonyms:
      - squad
      - department
      - group
  - name: use_case
    expr: "use_case"
    comment: "Registered AI use case"
    synonyms:
      - application
      - purpose
  - name: risk_tier
    expr: "risk_tier"
    comment: "Risk classification (low, medium, high)"
    synonyms:
      - risk level
      - sensitivity
measures:
  - name: total_tokens
    expr: "COALESCE(SUM(total_tokens), 0)"
    comment: "Total tokens consumed across all providers"
    synonyms:
      - token consumption
      - tokens used
  - name: total_cost
    expr: "COALESCE(SUM(total_cost_usd), 0)"
    comment: "Total estimated cost in USD"
    synonyms:
      - spend
      - cost
      - expenditure
  - name: total_sessions
    expr: "COALESCE(SUM(session_count), 0)"
    comment: "Total number of AI sessions"
    synonyms:
      - session count
      - interactions
  - name: total_policy_violations
    expr: "COALESCE(SUM(policy_violations), 0)"
    comment: "Count of policy violations detected"
    synonyms:
      - violations
      - policy breaches
      - compliance issues
  - name: total_high_risk_sessions
    expr: "COALESCE(SUM(high_risk_sessions), 0)"
    comment: "Sessions classified as high-risk"
    synonyms:
      - high risk count
      - risky sessions
      - sensitive sessions
$$;
