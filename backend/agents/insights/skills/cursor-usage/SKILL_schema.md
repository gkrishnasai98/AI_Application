## Schema

### cursor_sessions

**Description:** Raw Cursor IDE session records. One row per session.
**Grain:** session (unique session_id)

**Dimensions**
- **session_id** — unique session identifier
- **session_date** — date of the session (DATE)
- **model_used** — LLM model used during the session (gpt-4o, claude-sonnet-4, etc.)
- **session_type** — type of interaction (chat, completion, composer)
- **cursor_user** — Cursor user identifier

**Measures**
- **tokens_estimated** — estimated token consumption for the session
- **duration_mins** — session duration in minutes

---

### v_llm_token_summary (filtered: source = 'cursor')

**Description:** Unified token view — filter `source = 'cursor'` for Cursor-specific data.
**Grain:** model × day × user

**Dimensions**
- **source** — always 'cursor' when filtered
- **usage_date** — calendar date (mapped from session_date)
- **model** — model name (mapped from model_used)
- **user_identifier** — Cursor user ID

**Measures**
- **total_requests** — number of sessions (COUNT)
- **prompt_tokens** — estimated tokens (mapped from tokens_estimated)
- **completion_tokens** — always 0 for Cursor (not tracked separately)
- **total_tokens** — same as prompt_tokens for Cursor
- **cost_usd** — always 0 (Cursor cost is subscription-based)

---

### m_adoption_daily / m_adoption_weekly

**Description:** Tool adoption aggregates including Cursor user counts.
**Grain:** period

**Dimensions**
- **period_start** — time bucket start

**Measures (Cursor-relevant)**
- **cursor_users** — number of users with Cursor sessions in the period
- **active_users** — total active users across all tools
- **tool_adoption_rate_pct** — percentage of users using 2+ tools
