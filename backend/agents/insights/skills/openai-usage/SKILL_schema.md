## Schema

### openai_usage

**Description:** Raw daily OpenAI API consumption from the Usage API. One row per model per day.
**Grain:** model × day

**Dimensions**
- **usage_date** — calendar date of usage
- **model** — OpenAI model name (gpt-4o, gpt-4o-mini, o1-preview, o3-mini, etc.)
- **openai_user** — OpenAI user identifier

**Measures**
- **requests** — number of API calls
- **prompt_tokens** — input tokens consumed
- **completion_tokens** — output tokens generated
- **total_tokens** — prompt_tokens + completion_tokens
- **cost_usd** — estimated cost in US dollars

---

### v_llm_token_summary

**Description:** Unified token view across OpenAI and Cursor. Filter by `source` column.
**Grain:** source × model × day × user

**Dimensions**
- **source** — 'openai' or 'cursor'
- **usage_date** — calendar date
- **model** — model name
- **user_identifier** — user login or ID

**Measures**
- **total_requests** — number of API requests
- **prompt_tokens** — input tokens
- **completion_tokens** — output tokens
- **total_tokens** — all tokens combined
- **cost_usd** — estimated cost in USD

---

### v_daily_cost_summary

**Description:** One row per day with total cost and tokens across ALL sources (OpenAI, Cursor, Agent). Best for "how much did I spend today?" questions.
**Grain:** day

**Dimensions**
- **usage_date** — calendar date

**Measures**
- **openai_tokens** — OpenAI tokens consumed that day
- **openai_cost_usd** — OpenAI cost in dollars
- **openai_requests** — OpenAI API request count
- **cursor_tokens** — Cursor IDE tokens
- **cursor_sessions** — Cursor session count
- **agent_tokens** — Agent (Langfuse) tokens
- **agent_cost_usd** — Agent interaction cost
- **agent_traces** — number of agent conversations
- **total_tokens** — sum of all sources
- **total_cost_usd** — combined cost from all sources

---

### v_weekly_trends

**Description:** Aggregated by week. Use for week-over-week comparisons.
**Grain:** week

**Dimensions**
- **week_start** — Monday of each week

**Measures**
- **openai_tokens** — weekly OpenAI tokens
- **openai_cost_usd** — weekly OpenAI cost
- **cursor_tokens** — weekly Cursor tokens
- **agent_tokens** — weekly agent tokens
- **total_tokens** — all sources combined
- **total_cost_usd** — all cost combined
- **days_with_activity** — days with any usage that week

---

### v_model_performance

**Description:** Per-model efficiency metrics. Use for "which model is cheapest?" or model comparisons.
**Grain:** source × model (all time)

**Dimensions**
- **source** — 'openai' or 'cursor'
- **model** — model name

**Measures**
- **total_tokens** — total tokens consumed
- **total_cost_usd** — total cost
- **total_requests** — total API calls
- **cost_per_1k_tokens** — cost per 1000 tokens (lower is better)
- **avg_tokens_per_request** — average tokens per request
- **first_used** — first date model was used
- **last_used** — most recent use date
- **days_active** — number of distinct days used

---

### v_cost_breakdown

**Description:** Granular cost allocation by source, model, and user per day. For drill-down analysis.
**Grain:** source × model × user × day

**Dimensions**
- **source** — 'openai' or 'agent'
- **model** — model name
- **user_identifier** — user email or ID
- **usage_date** — date

**Measures**
- **tokens** — tokens consumed
- **cost_usd** — cost in USD
- **requests** — request or trace count

---

### m_cost_daily / m_cost_weekly

**Description:** Pre-computed cost aggregates at daily and weekly grain. Preferred for cost questions.
**Grain:** source × model × user × period

**Dimensions**
- **period_start** — start of time bucket (DATE)
- **source** — openai / cursor / agent
- **model** — model name
- **user_identifier** — user email or ID

**Measures**
- **total_cost_usd** — total spend in period
- **avg_cost_per_request** — cost per API call
- **cost_per_1k_tokens** — cost efficiency
- **budget_utilization_pct** — percentage of daily budget used
- **request_count** — number of requests

---

### m_tokens_daily / m_tokens_weekly

**Description:** Pre-computed token aggregates. Preferred for token analysis.
**Grain:** source × model × period

**Dimensions**
- **period_start** — start of time bucket
- **source** — openai / cursor / agent
- **model** — model name

**Measures**
- **total_tokens** — all tokens consumed
- **input_tokens** — prompt tokens
- **output_tokens** — completion tokens
- **avg_tokens_per_request** — tokens per call
- **input_output_ratio** — prompt / completion ratio
- **token_growth_rate_pct** — percent change from prior period

---

### m_performance_daily / m_performance_hourly

**Description:** Latency and throughput aggregates.
**Grain:** model × period

**Dimensions**
- **period_start** — start of time bucket
- **model** — model name

**Measures**
- **avg_latency_ms** — mean response time
- **p95_latency_ms** — 95th percentile latency
- **max_latency_ms** — worst case
- **total_requests** — request volume
- **requests_per_minute** — throughput
- **tool_call_rate** — percentage of requests using tools
