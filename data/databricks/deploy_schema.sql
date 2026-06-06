-- Databricks Unity Catalog schema deployment
-- Run with: scripts/deploy_databricks.py or manually in Databricks SQL Editor
-- Placeholders: {{catalog}} and {{schema}} are replaced at deploy time

-- Create schema if not exists
CREATE SCHEMA IF NOT EXISTS {{catalog}}.{{schema}};

USE CATALOG {{catalog}};
USE SCHEMA {{schema}};

-- OpenAI API usage data
CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.openai_usage (
    usage_date DATE NOT NULL,
    model STRING NOT NULL,
    requests INT,
    prompt_tokens BIGINT,
    completion_tokens BIGINT,
    total_tokens BIGINT,
    cost_usd DECIMAL(12, 6),
    openai_user STRING,
    ingested_at TIMESTAMP
)
USING DELTA
COMMENT 'OpenAI organization usage data aggregated daily by model';

-- GitHub commits
CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.github_commits (
    commit_sha STRING NOT NULL,
    repo STRING NOT NULL,
    author_login STRING,
    author_email STRING,
    commit_date TIMESTAMP,
    lines_added INT,
    lines_deleted INT,
    message STRING,
    ingested_at TIMESTAMP
)
USING DELTA
COMMENT 'GitHub commit history across monitored repositories';

-- GitHub pull requests
CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.github_pull_requests (
    pr_id STRING NOT NULL,
    repo STRING NOT NULL,
    pr_number INT,
    author_login STRING,
    created_at TIMESTAMP,
    merged_at TIMESTAMP,
    state STRING,
    additions INT,
    deletions INT,
    review_count INT,
    comments INT,
    ingested_at TIMESTAMP
)
USING DELTA
COMMENT 'GitHub pull request metadata and merge metrics';

-- GitHub repositories
CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.github_repos (
    repo_name STRING NOT NULL,
    owner STRING,
    language STRING,
    stars INT,
    forks INT,
    created_at TIMESTAMP,
    pushed_at TIMESTAMP,
    ingested_at TIMESTAMP
)
USING DELTA
COMMENT 'GitHub repository metadata';

-- GitHub Copilot seat assignments
CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.github_copilot_seats (
    login STRING,
    org_name STRING,
    last_activity_at TIMESTAMP,
    plan_type STRING,
    editor STRING,
    last_editor_used STRING,
    is_active BOOLEAN,
    ingested_at TIMESTAMP
)
USING DELTA
COMMENT 'GitHub Copilot seat utilization data';

-- Cursor IDE sessions
CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.cursor_sessions (
    session_id STRING NOT NULL,
    session_date DATE NOT NULL,
    model_used STRING,
    tokens_estimated BIGINT,
    duration_mins INT,
    session_type STRING,
    cursor_user STRING,
    ingested_at TIMESTAMP
)
USING DELTA
COMMENT 'Cursor IDE session telemetry with token estimates';

-- Langfuse agent traces
CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.langfuse_traces (
    trace_id STRING NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    user_id STRING,
    model STRING,
    prompt_tokens BIGINT,
    completion_tokens BIGINT,
    total_tokens BIGINT,
    latency_ms INT,
    cost_usd DECIMAL(12, 6),
    tool_calls INT,
    prompt_text STRING,
    ingested_at TIMESTAMP
)
USING DELTA
COMMENT 'Agent trace telemetry from Langfuse for monitoring and audit';

-- Cross-tool unified user identities
CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.unified_users (
    canonical_id STRING NOT NULL,
    github_login STRING,
    github_email STRING,
    openai_user STRING,
    cursor_user STRING,
    full_name STRING,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
)
USING DELTA
COMMENT 'Cross-tool identity mapping for developer analytics';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.claude_usage_events (
    event_id STRING NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    user_id STRING,
    user_email STRING,
    team STRING,
    repo STRING,
    branch STRING,
    jira_ticket STRING,
    session_id STRING,
    trace_id STRING,
    span_id STRING,
    provider STRING,
    tool STRING,
    model STRING,
    input_tokens BIGINT,
    output_tokens BIGINT,
    cache_creation_input_tokens BIGINT,
    cache_read_input_tokens BIGINT,
    total_tokens BIGINT,
    estimated_cost DECIMAL(12, 6),
    latency_ms INT,
    tool_call_count INT,
    mcp_server STRING,
    mcp_tool_name STRING,
    command_type STRING,
    permission_required BOOLEAN,
    permission_decision STRING,
    risk_tier STRING,
    use_case STRING,
    outcome STRING,
    error_flag BOOLEAN,
    ingested_at TIMESTAMP
)
USING DELTA
COMMENT 'Claude Code / Anthropic usage telemetry events';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.ai_use_case_registry (
    use_case_id STRING NOT NULL,
    use_case_name STRING NOT NULL,
    owner STRING,
    business_unit STRING,
    risk_tier STRING,
    data_classification STRING,
    approved_models STRING,
    allowed_tools STRING,
    human_approval_required BOOLEAN,
    status STRING,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
)
USING DELTA
COMMENT 'Registry of approved AI use cases with risk classification';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.ai_model_inventory (
    model_id STRING NOT NULL,
    provider STRING NOT NULL,
    model_name STRING NOT NULL,
    model_tier STRING,
    approved_for_use BOOLEAN,
    approved_use_cases STRING,
    retention_policy STRING,
    cost_per_1k_input_tokens DECIMAL(10, 6),
    cost_per_1k_output_tokens DECIMAL(10, 6)
)
USING DELTA
COMMENT 'Inventory of AI models with approval status and pricing';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.ai_policy_events (
    event_id STRING NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    user_email STRING,
    tool STRING,
    model STRING,
    use_case STRING,
    risk_tier STRING,
    policy_name STRING,
    policy_result STRING,
    severity STRING,
    reason STRING,
    remediation_status STRING
)
USING DELTA
COMMENT 'AI governance policy violation and warning events';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.ai_approval_events (
    approval_id STRING NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    user_email STRING,
    session_id STRING,
    action_type STRING,
    tool_name STRING,
    command_summary STRING,
    approval_status STRING,
    approver STRING,
    risk_tier STRING
)
USING DELTA
COMMENT 'Human approval events for high-risk AI actions';

CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.ai_prompt_audit (
    audit_id STRING NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    user_email STRING,
    tool STRING,
    model STRING,
    use_case STRING,
    prompt_hash STRING,
    prompt_preview STRING,
    sensitive_data_detected BOOLEAN,
    sensitive_data_types STRING,
    blocked BOOLEAN,
    reason STRING
)
USING DELTA
COMMENT 'Prompt audit trail with sensitive data detection';
