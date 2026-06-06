-- DuckDB schema for AI Demo App (real API ingestion)

CREATE TABLE IF NOT EXISTS openai_usage (
    usage_date DATE NOT NULL,
    model VARCHAR NOT NULL,
    requests INTEGER DEFAULT 0,
    prompt_tokens BIGINT DEFAULT 0,
    completion_tokens BIGINT DEFAULT 0,
    total_tokens BIGINT DEFAULT 0,
    cost_usd DECIMAL(12, 6) DEFAULT 0,
    openai_user VARCHAR,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS github_commits (
    commit_sha VARCHAR PRIMARY KEY,
    repo VARCHAR NOT NULL,
    author_login VARCHAR,
    author_email VARCHAR,
    commit_date TIMESTAMP,
    lines_added INTEGER DEFAULT 0,
    lines_deleted INTEGER DEFAULT 0,
    message VARCHAR,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS github_pull_requests (
    pr_id VARCHAR PRIMARY KEY,
    repo VARCHAR NOT NULL,
    pr_number INTEGER,
    author_login VARCHAR,
    created_at TIMESTAMP,
    merged_at TIMESTAMP,
    state VARCHAR,
    additions INTEGER DEFAULT 0,
    deletions INTEGER DEFAULT 0,
    review_count INTEGER DEFAULT 0,
    comments INTEGER DEFAULT 0,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS github_repos (
    repo_name VARCHAR PRIMARY KEY,
    owner VARCHAR,
    language VARCHAR,
    stars INTEGER DEFAULT 0,
    forks INTEGER DEFAULT 0,
    created_at TIMESTAMP,
    pushed_at TIMESTAMP,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS github_copilot_seats (
    login VARCHAR,
    org_name VARCHAR,
    last_activity_at TIMESTAMP,
    plan_type VARCHAR,
    editor VARCHAR,
    last_editor_used VARCHAR,
    is_active BOOLEAN DEFAULT TRUE,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cursor_sessions (
    session_id VARCHAR PRIMARY KEY,
    session_date DATE NOT NULL,
    model_used VARCHAR,
    tokens_estimated BIGINT DEFAULT 0,
    duration_mins INTEGER DEFAULT 0,
    session_type VARCHAR,
    cursor_user VARCHAR,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS langfuse_traces (
    trace_id VARCHAR PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    user_id VARCHAR,
    model VARCHAR,
    prompt_tokens BIGINT DEFAULT 0,
    completion_tokens BIGINT DEFAULT 0,
    total_tokens BIGINT DEFAULT 0,
    latency_ms INTEGER DEFAULT 0,
    cost_usd DECIMAL(12, 6) DEFAULT 0,
    tool_calls INTEGER DEFAULT 0,
    prompt_text VARCHAR,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS unified_users (
    canonical_id VARCHAR PRIMARY KEY,
    github_login VARCHAR,
    github_email VARCHAR,
    openai_user VARCHAR,
    cursor_user VARCHAR,
    full_name VARCHAR,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- Claude / Anthropic telemetry
-- ============================================================

CREATE TABLE IF NOT EXISTS claude_usage_events (
    event_id VARCHAR PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    user_id VARCHAR,
    user_email VARCHAR,
    team VARCHAR,
    repo VARCHAR,
    branch VARCHAR,
    jira_ticket VARCHAR,
    session_id VARCHAR,
    trace_id VARCHAR,
    span_id VARCHAR,
    provider VARCHAR DEFAULT 'anthropic',
    tool VARCHAR DEFAULT 'claude_code',
    model VARCHAR,
    input_tokens BIGINT DEFAULT 0,
    output_tokens BIGINT DEFAULT 0,
    cache_creation_input_tokens BIGINT DEFAULT 0,
    cache_read_input_tokens BIGINT DEFAULT 0,
    total_tokens BIGINT DEFAULT 0,
    estimated_cost DECIMAL(12, 6) DEFAULT 0,
    latency_ms INTEGER DEFAULT 0,
    tool_call_count INTEGER DEFAULT 0,
    mcp_server VARCHAR,
    mcp_tool_name VARCHAR,
    command_type VARCHAR,
    permission_required BOOLEAN DEFAULT FALSE,
    permission_decision VARCHAR,
    risk_tier VARCHAR,
    use_case VARCHAR,
    outcome VARCHAR,
    error_flag BOOLEAN DEFAULT FALSE,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- AI Governance tables
-- ============================================================

CREATE TABLE IF NOT EXISTS ai_use_case_registry (
    use_case_id VARCHAR PRIMARY KEY,
    use_case_name VARCHAR NOT NULL,
    owner VARCHAR,
    business_unit VARCHAR,
    risk_tier VARCHAR,
    data_classification VARCHAR,
    approved_models VARCHAR,
    allowed_tools VARCHAR,
    human_approval_required BOOLEAN DEFAULT FALSE,
    status VARCHAR DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS ai_model_inventory (
    model_id VARCHAR PRIMARY KEY,
    provider VARCHAR NOT NULL,
    model_name VARCHAR NOT NULL,
    model_tier VARCHAR,
    approved_for_use BOOLEAN DEFAULT TRUE,
    approved_use_cases VARCHAR,
    retention_policy VARCHAR,
    cost_per_1k_input_tokens DECIMAL(10, 6) DEFAULT 0,
    cost_per_1k_output_tokens DECIMAL(10, 6) DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ai_policy_events (
    event_id VARCHAR PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    user_email VARCHAR,
    tool VARCHAR,
    model VARCHAR,
    use_case VARCHAR,
    risk_tier VARCHAR,
    policy_name VARCHAR,
    policy_result VARCHAR,
    severity VARCHAR,
    reason VARCHAR,
    remediation_status VARCHAR DEFAULT 'open'
);

CREATE TABLE IF NOT EXISTS ai_approval_events (
    approval_id VARCHAR PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    user_email VARCHAR,
    session_id VARCHAR,
    action_type VARCHAR,
    tool_name VARCHAR,
    command_summary VARCHAR,
    approval_status VARCHAR,
    approver VARCHAR,
    risk_tier VARCHAR
);

CREATE TABLE IF NOT EXISTS ai_prompt_audit (
    audit_id VARCHAR PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    user_email VARCHAR,
    tool VARCHAR,
    model VARCHAR,
    use_case VARCHAR,
    prompt_hash VARCHAR,
    prompt_preview VARCHAR,
    sensitive_data_detected BOOLEAN DEFAULT FALSE,
    sensitive_data_types VARCHAR,
    blocked BOOLEAN DEFAULT FALSE,
    reason VARCHAR
);
