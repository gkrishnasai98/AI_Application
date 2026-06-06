-- Consumption layer views

CREATE OR REPLACE VIEW v_llm_token_summary AS
SELECT
    'openai' AS source,
    usage_date,
    model,
    SUM(requests) AS total_requests,
    SUM(prompt_tokens) AS prompt_tokens,
    SUM(completion_tokens) AS completion_tokens,
    SUM(total_tokens) AS total_tokens,
    SUM(cost_usd) AS cost_usd,
    openai_user AS user_identifier
FROM openai_usage
GROUP BY usage_date, model, openai_user
UNION ALL
SELECT
    'cursor' AS source,
    session_date AS usage_date,
    model_used AS model,
    COUNT(*) AS total_requests,
    SUM(tokens_estimated) AS prompt_tokens,
    0 AS completion_tokens,
    SUM(tokens_estimated) AS total_tokens,
    0.0 AS cost_usd,
    cursor_user AS user_identifier
FROM cursor_sessions
GROUP BY session_date, model_used, cursor_user;

CREATE OR REPLACE VIEW v_devex_summary AS
SELECT
    COALESCE(c.author_login, p.author_login) AS author_login,
    COUNT(DISTINCT c.commit_sha) AS total_commits,
    SUM(c.lines_added) AS total_lines_added,
    SUM(c.lines_deleted) AS total_lines_deleted,
    COUNT(DISTINCT p.pr_id) AS total_prs,
    SUM(CASE WHEN p.merged_at IS NOT NULL THEN 1 ELSE 0 END) AS merged_prs,
    AVG(CASE
        WHEN p.merged_at IS NOT NULL AND p.created_at IS NOT NULL
        THEN EXTRACT(EPOCH FROM (p.merged_at - p.created_at)) / 3600.0
    END) AS avg_pr_merge_hours
FROM github_commits c
FULL OUTER JOIN github_pull_requests p
    ON c.author_login = p.author_login
GROUP BY COALESCE(c.author_login, p.author_login);

CREATE OR REPLACE VIEW v_cross_tool_metrics AS
SELECT
    u.canonical_id,
    u.full_name,
    u.github_login,
    u.openai_user,
    u.cursor_user,
    COALESCE(o.total_openai_tokens, 0) AS openai_tokens,
    COALESCE(o.openai_cost, 0) AS openai_cost,
    COALESCE(cur.cursor_tokens, 0) AS cursor_tokens,
    COALESCE(d.total_commits, 0) AS github_commits,
    COALESCE(d.total_prs, 0) AS github_prs,
    COALESCE(lf.agent_tokens, 0) AS agent_tokens_used
FROM unified_users u
LEFT JOIN (
    SELECT openai_user, SUM(total_tokens) AS total_openai_tokens, SUM(cost_usd) AS openai_cost
    FROM openai_usage GROUP BY openai_user
) o ON u.openai_user = o.openai_user OR u.github_login = o.openai_user
LEFT JOIN (
    SELECT cursor_user, SUM(tokens_estimated) AS cursor_tokens
    FROM cursor_sessions GROUP BY cursor_user
) cur ON u.cursor_user = cur.cursor_user OR u.github_login = cur.cursor_user
LEFT JOIN v_devex_summary d ON u.github_login = d.author_login
LEFT JOIN (
    SELECT user_id, SUM(total_tokens) AS agent_tokens
    FROM langfuse_traces GROUP BY user_id
) lf ON u.canonical_id = lf.user_id OR u.github_login = lf.user_id;

CREATE OR REPLACE VIEW v_tool_adoption AS
SELECT
    u.canonical_id,
    u.full_name,
    CASE WHEN o.cnt > 0 THEN TRUE ELSE FALSE END AS uses_openai,
    CASE WHEN cur.cnt > 0 THEN TRUE ELSE FALSE END AS uses_cursor,
    CASE WHEN gh.cnt > 0 THEN TRUE ELSE FALSE END AS uses_github,
    CASE WHEN lf.cnt > 0 THEN TRUE ELSE FALSE END AS uses_agent,
    COALESCE(o.cnt, 0) AS openai_days_active,
    COALESCE(cur.cnt, 0) AS cursor_sessions_count,
    COALESCE(gh.cnt, 0) AS github_commits_count
FROM unified_users u
LEFT JOIN (SELECT openai_user, COUNT(DISTINCT usage_date) AS cnt FROM openai_usage GROUP BY openai_user) o
    ON u.openai_user = o.openai_user
LEFT JOIN (SELECT cursor_user, COUNT(*) AS cnt FROM cursor_sessions GROUP BY cursor_user) cur
    ON u.cursor_user = cur.cursor_user
LEFT JOIN (SELECT author_login, COUNT(*) AS cnt FROM github_commits GROUP BY author_login) gh
    ON u.github_login = gh.author_login
LEFT JOIN (SELECT user_id, COUNT(*) AS cnt FROM langfuse_traces GROUP BY user_id) lf
    ON u.canonical_id = lf.user_id;

CREATE OR REPLACE VIEW v_agent_usage AS
SELECT
    DATE_TRUNC('day', timestamp) AS usage_date,
    user_id,
    model,
    COUNT(*) AS trace_count,
    SUM(prompt_tokens) AS prompt_tokens,
    SUM(completion_tokens) AS completion_tokens,
    SUM(total_tokens) AS total_tokens,
    SUM(cost_usd) AS cost_usd,
    AVG(latency_ms) AS avg_latency_ms,
    SUM(tool_calls) AS tool_calls
FROM langfuse_traces
GROUP BY DATE_TRUNC('day', timestamp), user_id, model;

-- ============================================================
-- AI-FRIENDLY METRIC VIEWS
-- Pre-computed summaries optimized for natural language queries
-- ============================================================

-- Daily cost and token summary across ALL sources (one row per day)
CREATE OR REPLACE VIEW v_daily_cost_summary AS
SELECT
    d.usage_date,
    COALESCE(oai.openai_tokens, 0) AS openai_tokens,
    COALESCE(oai.openai_cost, 0) AS openai_cost_usd,
    COALESCE(oai.openai_requests, 0) AS openai_requests,
    COALESCE(cur.cursor_tokens, 0) AS cursor_tokens,
    COALESCE(cur.cursor_sessions, 0) AS cursor_sessions,
    COALESCE(agt.agent_tokens, 0) AS agent_tokens,
    COALESCE(agt.agent_cost, 0) AS agent_cost_usd,
    COALESCE(agt.agent_traces, 0) AS agent_traces,
    COALESCE(oai.openai_tokens, 0) + COALESCE(cur.cursor_tokens, 0) + COALESCE(agt.agent_tokens, 0) AS total_tokens,
    COALESCE(oai.openai_cost, 0) + COALESCE(agt.agent_cost, 0) AS total_cost_usd
FROM (
    SELECT DISTINCT usage_date FROM openai_usage
    UNION
    SELECT DISTINCT session_date FROM cursor_sessions
    UNION
    SELECT DISTINCT DATE_TRUNC('day', timestamp)::DATE FROM langfuse_traces
) d(usage_date)
LEFT JOIN (
    SELECT usage_date, SUM(total_tokens) AS openai_tokens, SUM(cost_usd) AS openai_cost, SUM(requests) AS openai_requests
    FROM openai_usage GROUP BY usage_date
) oai ON d.usage_date = oai.usage_date
LEFT JOIN (
    SELECT session_date, SUM(tokens_estimated) AS cursor_tokens, COUNT(*) AS cursor_sessions
    FROM cursor_sessions GROUP BY session_date
) cur ON d.usage_date = cur.session_date
LEFT JOIN (
    SELECT DATE_TRUNC('day', timestamp)::DATE AS dt, SUM(total_tokens) AS agent_tokens, SUM(cost_usd) AS agent_cost, COUNT(*) AS agent_traces
    FROM langfuse_traces GROUP BY DATE_TRUNC('day', timestamp)::DATE
) agt ON d.usage_date = agt.dt
ORDER BY d.usage_date DESC;

-- Weekly trends with week-over-week comparison
CREATE OR REPLACE VIEW v_weekly_trends AS
SELECT
    DATE_TRUNC('week', usage_date)::DATE AS week_start,
    SUM(openai_tokens) AS openai_tokens,
    SUM(openai_cost_usd) AS openai_cost_usd,
    SUM(openai_requests) AS openai_requests,
    SUM(cursor_tokens) AS cursor_tokens,
    SUM(cursor_sessions) AS cursor_sessions,
    SUM(agent_tokens) AS agent_tokens,
    SUM(agent_cost_usd) AS agent_cost_usd,
    SUM(agent_traces) AS agent_traces,
    SUM(total_tokens) AS total_tokens,
    SUM(total_cost_usd) AS total_cost_usd,
    COUNT(*) AS days_with_activity
FROM v_daily_cost_summary
GROUP BY DATE_TRUNC('week', usage_date)::DATE
ORDER BY week_start DESC;

-- Per-model performance metrics (cost efficiency, usage share)
CREATE OR REPLACE VIEW v_model_performance AS
SELECT
    source,
    model,
    SUM(total_tokens) AS total_tokens,
    SUM(cost_usd) AS total_cost_usd,
    SUM(total_requests) AS total_requests,
    CASE WHEN SUM(total_tokens) > 0 THEN SUM(cost_usd) / SUM(total_tokens) * 1000 ELSE 0 END AS cost_per_1k_tokens,
    CASE WHEN SUM(total_requests) > 0 THEN CAST(SUM(total_tokens) AS DOUBLE) / SUM(total_requests) ELSE 0 END AS avg_tokens_per_request,
    MIN(usage_date) AS first_used,
    MAX(usage_date) AS last_used,
    COUNT(DISTINCT usage_date) AS days_active
FROM v_llm_token_summary
GROUP BY source, model
ORDER BY total_tokens DESC;

-- User activity timeline (daily heatmap-style data per user)
CREATE OR REPLACE VIEW v_user_activity_timeline AS
SELECT
    u.canonical_id,
    u.full_name,
    u.github_login,
    d.activity_date,
    COALESCE(oai.tokens, 0) AS openai_tokens,
    COALESCE(oai.cost, 0) AS openai_cost_usd,
    COALESCE(cur.tokens, 0) AS cursor_tokens,
    COALESCE(gh.commits, 0) AS github_commits,
    COALESCE(gh.prs_opened, 0) AS prs_opened,
    COALESCE(agt.traces, 0) AS agent_interactions,
    COALESCE(oai.tokens, 0) + COALESCE(cur.tokens, 0) + COALESCE(agt.tokens, 0) AS total_ai_tokens
FROM unified_users u
CROSS JOIN (
    SELECT DISTINCT usage_date AS activity_date FROM openai_usage
    UNION
    SELECT DISTINCT session_date FROM cursor_sessions
    UNION
    SELECT DISTINCT DATE_TRUNC('day', commit_date)::DATE FROM github_commits
) d
LEFT JOIN (
    SELECT openai_user, usage_date, SUM(total_tokens) AS tokens, SUM(cost_usd) AS cost
    FROM openai_usage GROUP BY openai_user, usage_date
) oai ON (u.openai_user = oai.openai_user OR u.github_email = oai.openai_user) AND d.activity_date = oai.usage_date
LEFT JOIN (
    SELECT cursor_user, session_date, SUM(tokens_estimated) AS tokens
    FROM cursor_sessions GROUP BY cursor_user, session_date
) cur ON (u.cursor_user = cur.cursor_user OR u.github_login = cur.cursor_user) AND d.activity_date = cur.session_date
LEFT JOIN (
    SELECT author_login, DATE_TRUNC('day', commit_date)::DATE AS dt, COUNT(*) AS commits, 0 AS prs_opened
    FROM github_commits GROUP BY author_login, DATE_TRUNC('day', commit_date)::DATE
) gh ON u.github_login = gh.author_login AND d.activity_date = gh.dt
LEFT JOIN (
    SELECT user_id, DATE_TRUNC('day', timestamp)::DATE AS dt, COUNT(*) AS traces, SUM(total_tokens) AS tokens
    FROM langfuse_traces GROUP BY user_id, DATE_TRUNC('day', timestamp)::DATE
) agt ON (u.canonical_id = agt.user_id OR u.github_login = agt.user_id) AND d.activity_date = agt.dt
WHERE COALESCE(oai.tokens, 0) + COALESCE(cur.tokens, 0) + COALESCE(gh.commits, 0) + COALESCE(agt.traces, 0) > 0;

-- Cost breakdown by source, model, and user (for budget analysis)
CREATE OR REPLACE VIEW v_cost_breakdown AS
SELECT
    'openai' AS source,
    model,
    openai_user AS user_identifier,
    usage_date,
    SUM(total_tokens) AS tokens,
    SUM(cost_usd) AS cost_usd,
    SUM(requests) AS requests
FROM openai_usage
GROUP BY model, openai_user, usage_date
UNION ALL
SELECT
    'agent' AS source,
    model,
    user_id AS user_identifier,
    DATE_TRUNC('day', timestamp)::DATE AS usage_date,
    SUM(total_tokens) AS tokens,
    SUM(cost_usd) AS cost_usd,
    COUNT(*) AS requests
FROM langfuse_traces
GROUP BY model, user_id, DATE_TRUNC('day', timestamp)::DATE
ORDER BY usage_date DESC, cost_usd DESC;
