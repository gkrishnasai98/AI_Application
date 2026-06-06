-- Materialized Metric Aggregates
-- Pre-computed measures at hourly/daily/weekly grains
-- Refreshed via backend/ingestion/materialize.py (truncate + INSERT SELECT)

-- ============================================================
-- 1. COST METRICS (hourly, daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS m_cost_hourly (
    period_start TIMESTAMP NOT NULL,
    source VARCHAR NOT NULL,
    model VARCHAR NOT NULL,
    user_identifier VARCHAR,
    total_cost_usd DECIMAL(12, 6),
    avg_cost_per_request DECIMAL(12, 6),
    cost_per_1k_tokens DECIMAL(12, 6),
    budget_utilization_pct DECIMAL(5, 2),
    request_count INTEGER
);

CREATE TABLE IF NOT EXISTS m_cost_daily (
    period_start DATE NOT NULL,
    source VARCHAR NOT NULL,
    model VARCHAR NOT NULL,
    user_identifier VARCHAR,
    total_cost_usd DECIMAL(12, 6),
    avg_cost_per_request DECIMAL(12, 6),
    cost_per_1k_tokens DECIMAL(12, 6),
    budget_utilization_pct DECIMAL(5, 2),
    request_count INTEGER
);

CREATE TABLE IF NOT EXISTS m_cost_weekly (
    period_start DATE NOT NULL,
    source VARCHAR NOT NULL,
    model VARCHAR NOT NULL,
    user_identifier VARCHAR,
    total_cost_usd DECIMAL(12, 6),
    avg_cost_per_request DECIMAL(12, 6),
    cost_per_1k_tokens DECIMAL(12, 6),
    budget_utilization_pct DECIMAL(5, 2),
    request_count INTEGER
);

-- ============================================================
-- 2. TOKEN METRICS (hourly, daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS m_tokens_hourly (
    period_start TIMESTAMP NOT NULL,
    source VARCHAR NOT NULL,
    model VARCHAR NOT NULL,
    total_tokens BIGINT,
    input_tokens BIGINT,
    output_tokens BIGINT,
    avg_tokens_per_request DOUBLE,
    input_output_ratio DOUBLE,
    token_growth_rate_pct DOUBLE
);

CREATE TABLE IF NOT EXISTS m_tokens_daily (
    period_start DATE NOT NULL,
    source VARCHAR NOT NULL,
    model VARCHAR NOT NULL,
    total_tokens BIGINT,
    input_tokens BIGINT,
    output_tokens BIGINT,
    avg_tokens_per_request DOUBLE,
    input_output_ratio DOUBLE,
    token_growth_rate_pct DOUBLE
);

CREATE TABLE IF NOT EXISTS m_tokens_weekly (
    period_start DATE NOT NULL,
    source VARCHAR NOT NULL,
    model VARCHAR NOT NULL,
    total_tokens BIGINT,
    input_tokens BIGINT,
    output_tokens BIGINT,
    avg_tokens_per_request DOUBLE,
    input_output_ratio DOUBLE,
    token_growth_rate_pct DOUBLE
);

-- ============================================================
-- 3. PERFORMANCE METRICS (hourly, daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS m_performance_hourly (
    period_start TIMESTAMP NOT NULL,
    model VARCHAR NOT NULL,
    avg_latency_ms DOUBLE,
    p95_latency_ms DOUBLE,
    max_latency_ms INTEGER,
    total_requests INTEGER,
    requests_per_minute DOUBLE,
    tool_call_rate DOUBLE
);

CREATE TABLE IF NOT EXISTS m_performance_daily (
    period_start DATE NOT NULL,
    model VARCHAR NOT NULL,
    avg_latency_ms DOUBLE,
    p95_latency_ms DOUBLE,
    max_latency_ms INTEGER,
    total_requests INTEGER,
    requests_per_minute DOUBLE,
    tool_call_rate DOUBLE
);

CREATE TABLE IF NOT EXISTS m_performance_weekly (
    period_start DATE NOT NULL,
    model VARCHAR NOT NULL,
    avg_latency_ms DOUBLE,
    p95_latency_ms DOUBLE,
    max_latency_ms INTEGER,
    total_requests INTEGER,
    requests_per_minute DOUBLE,
    tool_call_rate DOUBLE
);

-- ============================================================
-- 4. DEVEX METRICS (daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS m_devex_daily (
    period_start DATE NOT NULL,
    author_login VARCHAR NOT NULL,
    commits INTEGER,
    prs_opened INTEGER,
    prs_merged INTEGER,
    avg_pr_cycle_hours DOUBLE,
    avg_lines_per_commit DOUBLE,
    review_turnaround_hours DOUBLE
);

CREATE TABLE IF NOT EXISTS m_devex_weekly (
    period_start DATE NOT NULL,
    author_login VARCHAR NOT NULL,
    commits INTEGER,
    prs_opened INTEGER,
    prs_merged INTEGER,
    avg_pr_cycle_hours DOUBLE,
    avg_lines_per_commit DOUBLE,
    review_turnaround_hours DOUBLE
);

-- ============================================================
-- 5. ADOPTION METRICS (daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS m_adoption_daily (
    period_start DATE NOT NULL,
    active_users INTEGER,
    new_users INTEGER,
    openai_users INTEGER,
    cursor_users INTEGER,
    github_users INTEGER,
    agent_users INTEGER,
    avg_sessions_per_user DOUBLE,
    tool_adoption_rate_pct DOUBLE
);

CREATE TABLE IF NOT EXISTS m_adoption_weekly (
    period_start DATE NOT NULL,
    active_users INTEGER,
    new_users INTEGER,
    openai_users INTEGER,
    cursor_users INTEGER,
    github_users INTEGER,
    agent_users INTEGER,
    avg_sessions_per_user DOUBLE,
    tool_adoption_rate_pct DOUBLE
);

-- ============================================================
-- 6. GOVERNANCE METRICS (daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS m_governance_daily (
    period_start DATE NOT NULL,
    provider VARCHAR,
    model VARCHAR,
    team VARCHAR,
    use_case VARCHAR,
    risk_tier VARCHAR,
    total_tokens BIGINT,
    total_cost_usd DECIMAL(12, 6),
    session_count INTEGER,
    policy_violations INTEGER,
    high_risk_sessions INTEGER
);

CREATE TABLE IF NOT EXISTS m_governance_weekly (
    period_start DATE NOT NULL,
    provider VARCHAR,
    model VARCHAR,
    team VARCHAR,
    use_case VARCHAR,
    risk_tier VARCHAR,
    total_tokens BIGINT,
    total_cost_usd DECIMAL(12, 6),
    session_count INTEGER,
    policy_violations INTEGER,
    high_risk_sessions INTEGER
);

-- ============================================================
-- 7. CLAUDE USAGE METRICS (daily, weekly)
-- ============================================================

CREATE TABLE IF NOT EXISTS m_claude_usage_daily (
    period_start DATE NOT NULL,
    model VARCHAR,
    team VARCHAR,
    use_case VARCHAR,
    total_tokens BIGINT,
    input_tokens BIGINT,
    output_tokens BIGINT,
    cache_creation_tokens BIGINT,
    cache_read_tokens BIGINT,
    total_cost_usd DECIMAL(12, 6),
    session_count INTEGER,
    mcp_calls INTEGER,
    permission_requests INTEGER,
    error_count INTEGER
);

CREATE TABLE IF NOT EXISTS m_claude_usage_weekly (
    period_start DATE NOT NULL,
    model VARCHAR,
    team VARCHAR,
    use_case VARCHAR,
    total_tokens BIGINT,
    input_tokens BIGINT,
    output_tokens BIGINT,
    cache_creation_tokens BIGINT,
    cache_read_tokens BIGINT,
    total_cost_usd DECIMAL(12, 6),
    session_count INTEGER,
    mcp_calls INTEGER,
    permission_requests INTEGER,
    error_count INTEGER
);

-- ============================================================
-- 8. POLICY EVENTS AGGREGATE (daily)
-- ============================================================

CREATE TABLE IF NOT EXISTS m_policy_events_daily (
    period_start DATE NOT NULL,
    severity VARCHAR,
    use_case VARCHAR,
    team VARCHAR,
    violation_count INTEGER,
    warning_count INTEGER,
    open_count INTEGER,
    resolved_count INTEGER
);

-- ============================================================
-- 9. APPROVAL EVENTS AGGREGATE (daily)
-- ============================================================

CREATE TABLE IF NOT EXISTS m_approval_events_daily (
    period_start DATE NOT NULL,
    risk_tier VARCHAR,
    action_type VARCHAR,
    approved_count INTEGER,
    denied_count INTEGER,
    pending_count INTEGER,
    total_count INTEGER
);
