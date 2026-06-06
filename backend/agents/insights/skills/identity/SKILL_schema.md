## Schema

### unified_users

**Description:** Master identity table mapping a person across all integrated tools.
**Grain:** person (unique canonical_id)

**Dimensions**
- **canonical_id** — primary identity key (usually matches github_login)
- **github_login** — GitHub username
- **github_email** — GitHub email address
- **openai_user** — OpenAI user identifier
- **cursor_user** — Cursor IDE user identifier
- **full_name** — display name
- **created_at** — when the identity was first registered
- **updated_at** — last time the record was updated

---

### v_cross_tool_metrics

**Description:** Combined usage metrics per canonical user across all tools. Pre-joined from openai_usage, cursor_sessions, github_commits, and langfuse_traces.
**Grain:** person (unique canonical_id)

**Dimensions**
- **canonical_id** — user primary key
- **full_name** — display name
- **github_login** — GitHub username
- **openai_user** — OpenAI user identifier
- **cursor_user** — Cursor user identifier

**Measures**
- **openai_tokens** — total OpenAI tokens consumed (all time)
- **openai_cost** — total OpenAI cost in USD
- **cursor_tokens** — total Cursor IDE tokens
- **github_commits** — total commit count
- **github_prs** — total pull request count
- **agent_tokens_used** — total agent interaction tokens (from Langfuse)

---

### v_tool_adoption

**Description:** Boolean flags and counts indicating which tools each developer uses.
**Grain:** person (unique canonical_id)

**Dimensions**
- **canonical_id** — user primary key
- **full_name** — display name

**Measures**
- **uses_openai** — TRUE if user has any OpenAI usage
- **uses_cursor** — TRUE if user has any Cursor sessions
- **uses_github** — TRUE if user has any GitHub commits
- **uses_agent** — TRUE if user has any agent interactions
- **openai_days_active** — number of days with OpenAI usage
- **cursor_sessions_count** — total Cursor sessions
- **github_commits_count** — total GitHub commits

---

### v_user_activity_timeline

**Description:** Daily activity heatmap per user across all tools.
**Grain:** person × day

**Dimensions**
- **canonical_id** — user primary key
- **full_name** — display name
- **github_login** — GitHub username
- **activity_date** — calendar date

**Measures**
- **openai_tokens** — OpenAI tokens that day
- **openai_cost_usd** — OpenAI cost that day
- **cursor_tokens** — Cursor tokens that day
- **github_commits** — commits that day
- **prs_opened** — PRs opened that day
- **agent_interactions** — agent conversation count
- **total_ai_tokens** — sum of all AI tokens that day
