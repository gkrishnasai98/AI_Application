-- Materialized Metric Aggregates — Databricks Delta Tables
-- Placeholders: {{catalog}} and {{schema}} are replaced at deploy time

USE CATALOG {{catalog}};
USE SCHEMA {{schema}};

-- ============================================================
-- 1. COST METRICS (hourly, daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_cost_hourly (
    period_start TIMESTAMP NOT NULL,
    source STRING NOT NULL,
    model STRING NOT NULL,
    user_identifier STRING,
    total_cost_usd DECIMAL(12, 6),
    avg_cost_per_request DECIMAL(12, 6),
    cost_per_1k_tokens DECIMAL(12, 6),
    budget_utilization_pct DECIMAL(5, 2),
    request_count INT
)
USING DELTA
COMMENT 'Hourly cost measures by source, model, user';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_cost_daily (
    period_start DATE NOT NULL,
    source STRING NOT NULL,
    model STRING NOT NULL,
    user_identifier STRING,
    total_cost_usd DECIMAL(12, 6),
    avg_cost_per_request DECIMAL(12, 6),
    cost_per_1k_tokens DECIMAL(12, 6),
    budget_utilization_pct DECIMAL(5, 2),
    request_count INT
)
USING DELTA
COMMENT 'Daily cost measures by source, model, user';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_cost_weekly (
    period_start DATE NOT NULL,
    source STRING NOT NULL,
    model STRING NOT NULL,
    user_identifier STRING,
    total_cost_usd DECIMAL(12, 6),
    avg_cost_per_request DECIMAL(12, 6),
    cost_per_1k_tokens DECIMAL(12, 6),
    budget_utilization_pct DECIMAL(5, 2),
    request_count INT
)
USING DELTA
COMMENT 'Weekly cost measures by source, model, user';

-- ============================================================
-- 2. TOKEN METRICS (hourly, daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_tokens_hourly (
    period_start TIMESTAMP NOT NULL,
    source STRING NOT NULL,
    model STRING NOT NULL,
    total_tokens BIGINT,
    input_tokens BIGINT,
    output_tokens BIGINT,
    avg_tokens_per_request DOUBLE,
    input_output_ratio DOUBLE,
    token_growth_rate_pct DOUBLE
)
USING DELTA
COMMENT 'Hourly token consumption measures by source and model';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_tokens_daily (
    period_start DATE NOT NULL,
    source STRING NOT NULL,
    model STRING NOT NULL,
    total_tokens BIGINT,
    input_tokens BIGINT,
    output_tokens BIGINT,
    avg_tokens_per_request DOUBLE,
    input_output_ratio DOUBLE,
    token_growth_rate_pct DOUBLE
)
USING DELTA
COMMENT 'Daily token consumption measures by source and model';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_tokens_weekly (
    period_start DATE NOT NULL,
    source STRING NOT NULL,
    model STRING NOT NULL,
    total_tokens BIGINT,
    input_tokens BIGINT,
    output_tokens BIGINT,
    avg_tokens_per_request DOUBLE,
    input_output_ratio DOUBLE,
    token_growth_rate_pct DOUBLE
)
USING DELTA
COMMENT 'Weekly token consumption measures by source and model';

-- ============================================================
-- 3. PERFORMANCE METRICS (hourly, daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_performance_hourly (
    period_start TIMESTAMP NOT NULL,
    model STRING NOT NULL,
    avg_latency_ms DOUBLE,
    p95_latency_ms DOUBLE,
    max_latency_ms INT,
    total_requests INT,
    requests_per_minute DOUBLE,
    tool_call_rate DOUBLE
)
USING DELTA
COMMENT 'Hourly agent performance measures (latency, throughput)';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_performance_daily (
    period_start DATE NOT NULL,
    model STRING NOT NULL,
    avg_latency_ms DOUBLE,
    p95_latency_ms DOUBLE,
    max_latency_ms INT,
    total_requests INT,
    requests_per_minute DOUBLE,
    tool_call_rate DOUBLE
)
USING DELTA
COMMENT 'Daily agent performance measures (latency, throughput)';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_performance_weekly (
    period_start DATE NOT NULL,
    model STRING NOT NULL,
    avg_latency_ms DOUBLE,
    p95_latency_ms DOUBLE,
    max_latency_ms INT,
    total_requests INT,
    requests_per_minute DOUBLE,
    tool_call_rate DOUBLE
)
USING DELTA
COMMENT 'Weekly agent performance measures (latency, throughput)';

-- ============================================================
-- 4. DEVEX METRICS (daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_devex_daily (
    period_start DATE NOT NULL,
    author_login STRING NOT NULL,
    commits INT,
    prs_opened INT,
    prs_merged INT,
    avg_pr_cycle_hours DOUBLE,
    avg_lines_per_commit DOUBLE,
    review_turnaround_hours DOUBLE
)
USING DELTA
COMMENT 'Daily developer experience measures per author';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_devex_weekly (
    period_start DATE NOT NULL,
    author_login STRING NOT NULL,
    commits INT,
    prs_opened INT,
    prs_merged INT,
    avg_pr_cycle_hours DOUBLE,
    avg_lines_per_commit DOUBLE,
    review_turnaround_hours DOUBLE
)
USING DELTA
COMMENT 'Weekly developer experience measures per author';

-- ============================================================
-- 5. ADOPTION METRICS (daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_adoption_daily (
    period_start DATE NOT NULL,
    active_users INT,
    new_users INT,
    openai_users INT,
    cursor_users INT,
    github_users INT,
    agent_users INT,
    avg_sessions_per_user DOUBLE,
    tool_adoption_rate_pct DOUBLE
)
USING DELTA
COMMENT 'Daily adoption and user activity measures';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_adoption_weekly (
    period_start DATE NOT NULL,
    active_users INT,
    new_users INT,
    openai_users INT,
    cursor_users INT,
    github_users INT,
    agent_users INT,
    avg_sessions_per_user DOUBLE,
    tool_adoption_rate_pct DOUBLE
)
USING DELTA
COMMENT 'Weekly adoption and user activity measures';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_governance_daily (
    period_start DATE NOT NULL,
    provider STRING,
    model STRING,
    team STRING,
    use_case STRING,
    risk_tier STRING,
    total_tokens BIGINT,
    total_cost_usd DECIMAL(12, 6),
    session_count INT,
    policy_violations INT,
    high_risk_sessions INT
)
USING DELTA
COMMENT 'Daily governance metrics by provider, model, team, and risk tier';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_governance_weekly (
    period_start DATE NOT NULL,
    provider STRING,
    model STRING,
    team STRING,
    use_case STRING,
    risk_tier STRING,
    total_tokens BIGINT,
    total_cost_usd DECIMAL(12, 6),
    session_count INT,
    policy_violations INT,
    high_risk_sessions INT
)
USING DELTA
COMMENT 'Weekly governance metrics by provider, model, team, and risk tier';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_claude_usage_daily (
    period_start DATE NOT NULL,
    model STRING,
    team STRING,
    use_case STRING,
    total_tokens BIGINT,
    input_tokens BIGINT,
    output_tokens BIGINT,
    cache_creation_tokens BIGINT,
    cache_read_tokens BIGINT,
    total_cost_usd DECIMAL(12, 6),
    session_count INT,
    mcp_calls INT,
    permission_requests INT,
    error_count INT
)
USING DELTA
COMMENT 'Daily Claude usage metrics including cache and MCP details';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_claude_usage_weekly (
    period_start DATE NOT NULL,
    model STRING,
    team STRING,
    use_case STRING,
    total_tokens BIGINT,
    input_tokens BIGINT,
    output_tokens BIGINT,
    cache_creation_tokens BIGINT,
    cache_read_tokens BIGINT,
    total_cost_usd DECIMAL(12, 6),
    session_count INT,
    mcp_calls INT,
    permission_requests INT,
    error_count INT
)
USING DELTA
COMMENT 'Weekly Claude usage metrics including cache and MCP details';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_policy_events_daily (
    period_start DATE NOT NULL,
    severity STRING,
    use_case STRING,
    team STRING,
    violation_count INT,
    warning_count INT,
    open_count INT,
    resolved_count INT
)
USING DELTA
COMMENT 'Daily policy event aggregates by severity and use case';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.m_approval_events_daily (
    period_start DATE NOT NULL,
    risk_tier STRING,
    action_type STRING,
    approved_count INT,
    denied_count INT,
    pending_count INT,
    total_count INT
)
USING DELTA
COMMENT 'Daily approval event aggregates by risk tier and action type';
