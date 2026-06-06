## Schema

### claude_usage_events

**Description:** Raw Claude/Anthropic usage telemetry events with full detail including cache tokens, MCP tool usage, and permissions.
**Grain:** event (unique event_id)

**Dimensions**
- **event_id** — unique event identifier
- **timestamp** — when the event occurred
- **user_id** — user identifier
- **user_email** — user email address
- **team** — engineering team
- **repo** — repository context
- **branch** — git branch
- **jira_ticket** — linked Jira ticket
- **session_id** — Claude session identifier
- **trace_id** — observability trace ID
- **span_id** — observability span ID
- **provider** — always 'anthropic'
- **tool** — tool name (claude_code, api, etc.)
- **model** — Claude model (sonnet-4, opus-4, haiku-3.5)
- **mcp_server** — MCP server used (if any)
- **mcp_tool_name** — MCP tool invoked
- **command_type** — type of command executed
- **permission_required** — whether human approval was needed (BOOLEAN)
- **permission_decision** — approved/denied/not_required
- **risk_tier** — risk classification (low, medium, high)
- **use_case** — registered use case ID
- **outcome** — success/failure/partial
- **error_flag** — whether an error occurred (BOOLEAN)

**Measures**
- **input_tokens** — input/prompt tokens
- **output_tokens** — output/completion tokens
- **cache_creation_input_tokens** — tokens used to create prompt cache
- **cache_read_input_tokens** — tokens served from cache
- **total_tokens** — all tokens combined
- **estimated_cost** — cost in USD
- **latency_ms** — response latency in milliseconds
- **tool_call_count** — number of tool invocations in the session

---

### ai_use_case_registry

**Description:** Registry of approved AI use cases with risk classification and access controls.
**Grain:** use case (unique use_case_id)

**Dimensions**
- **use_case_id** — unique identifier (e.g. uc-code-assist, uc-doc-gen)
- **use_case_name** — human-readable name
- **owner** — responsible person
- **business_unit** — team or department
- **risk_tier** — low, medium, or high
- **data_classification** — internal, confidential, public
- **approved_models** — comma-separated list of approved model names
- **allowed_tools** — comma-separated list of allowed tools
- **human_approval_required** — whether actions need human sign-off (BOOLEAN)
- **status** — active, deprecated, pending

---

### ai_model_inventory

**Description:** Inventory of approved AI models with pricing and governance metadata.
**Grain:** model (unique model_id)

**Dimensions**
- **model_id** — unique model identifier
- **provider** — openai, anthropic, etc.
- **model_name** — display name
- **model_tier** — standard, premium, experimental
- **approved_for_use** — whether the model is currently approved (BOOLEAN)
- **approved_use_cases** — comma-separated use case IDs
- **retention_policy** — data retention rule (30d, 90d, none)

**Measures**
- **cost_per_1k_input_tokens** — input pricing
- **cost_per_1k_output_tokens** — output pricing

---

### ai_policy_events

**Description:** Policy violation and warning events detected during AI usage.
**Grain:** event (unique event_id)

**Dimensions**
- **event_id** — unique event identifier
- **timestamp** — when the violation was detected
- **user_email** — user involved
- **tool** — tool that triggered the event
- **model** — model in use
- **use_case** — associated use case
- **risk_tier** — risk classification
- **policy_name** — name of the policy violated
- **policy_result** — 'violation' or 'warning'
- **severity** — critical, high, medium, low
- **reason** — description of why the policy was triggered
- **remediation_status** — open, in_progress, resolved

---

### ai_approval_events

**Description:** Human approval workflow events for high-risk AI actions.
**Grain:** approval (unique approval_id)

**Dimensions**
- **approval_id** — unique identifier
- **timestamp** — when approval was requested
- **user_email** — user requesting the action
- **session_id** — associated session
- **action_type** — type of action (file_write, deploy, data_access)
- **tool_name** — tool requiring approval
- **command_summary** — description of the action
- **approval_status** — approved, denied, pending
- **approver** — who approved/denied
- **risk_tier** — risk classification

---

### ai_prompt_audit

**Description:** Prompt audit trail with sensitive data detection results.
**Grain:** audit entry (unique audit_id)

**Dimensions**
- **audit_id** — unique identifier
- **timestamp** — when the prompt was audited
- **user_email** — user who sent the prompt
- **tool** — tool used
- **model** — model used
- **use_case** — associated use case
- **prompt_hash** — hash of the prompt content
- **prompt_preview** — first ~300 chars of the prompt
- **sensitive_data_detected** — whether sensitive data was found (BOOLEAN)
- **sensitive_data_types** — comma-separated types (PII, credentials, financial)
- **blocked** — whether the prompt was blocked (BOOLEAN)
- **reason** — why it was blocked (if applicable)

---

### m_governance_daily / m_governance_weekly

**Description:** Pre-computed governance cost and risk aggregates combining OpenAI and Claude usage.
**Grain:** provider × model × team × use_case × risk_tier × period

**Dimensions**
- **period_start** — start of time bucket (DATE)
- **provider** — openai or anthropic
- **model** — model name
- **team** — engineering team
- **use_case** — registered use case ID
- **risk_tier** — low, medium, high

**Measures**
- **total_tokens** — tokens consumed
- **total_cost_usd** — cost in USD
- **session_count** — number of sessions
- **policy_violations** — violation count in period
- **high_risk_sessions** — sessions classified as high risk

---

### m_claude_usage_daily / m_claude_usage_weekly

**Description:** Pre-computed Claude/Anthropic usage aggregates.
**Grain:** model × team × use_case × period

**Dimensions**
- **period_start** — time bucket (DATE)
- **model** — Claude model name
- **team** — engineering team
- **use_case** — registered use case

**Measures**
- **total_tokens** — all tokens
- **input_tokens** — prompt tokens
- **output_tokens** — completion tokens
- **cache_creation_tokens** — tokens for cache creation
- **cache_read_tokens** — tokens served from cache
- **total_cost_usd** — estimated cost
- **session_count** — number of sessions
- **mcp_calls** — MCP tool invocations
- **permission_requests** — actions needing approval
- **error_count** — error events

---

### m_policy_events_daily

**Description:** Daily policy violation and warning aggregates.
**Grain:** severity × use_case × team × day

**Dimensions**
- **period_start** — date
- **severity** — critical, high, medium, low
- **use_case** — affected use case
- **team** — team involved

**Measures**
- **violation_count** — number of violations
- **warning_count** — number of warnings
- **open_count** — unresolved events
- **resolved_count** — resolved events

---

### m_approval_events_daily

**Description:** Daily approval workflow aggregates.
**Grain:** risk_tier × action_type × day

**Dimensions**
- **period_start** — date
- **risk_tier** — risk classification
- **action_type** — type of action requiring approval

**Measures**
- **approved_count** — approved actions
- **denied_count** — denied actions
- **pending_count** — pending actions
- **total_count** — total approval requests
