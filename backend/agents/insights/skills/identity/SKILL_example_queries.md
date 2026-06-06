# Example Queries — Identity

## Purpose
Canonical SQL patterns for resolving user identities and building 360-degree views.

## Example Queries

### 1. Find a user by any identifier
```sql
SELECT * FROM unified_users
WHERE canonical_id ILIKE '%krishna%'
   OR github_login ILIKE '%krishna%'
   OR github_email ILIKE '%krishna%'
   OR full_name ILIKE '%krishna%'
   OR openai_user ILIKE '%krishna%'
   OR cursor_user ILIKE '%krishna%'
LIMIT 10;
```

### 2. Full 360-degree view for a user
```sql
SELECT * FROM v_cross_tool_metrics
WHERE github_login = 'krishna';
```

### 3. Most active developers across all tools
```sql
SELECT canonical_id, full_name,
       openai_tokens + cursor_tokens + agent_tokens_used AS total_ai_tokens,
       github_commits, github_prs
FROM v_cross_tool_metrics
ORDER BY total_ai_tokens DESC
LIMIT 10;
```

### 4. Tool adoption overview
```sql
SELECT full_name, uses_openai, uses_cursor, uses_github, uses_agent,
       openai_days_active, cursor_sessions_count, github_commits_count
FROM v_tool_adoption
ORDER BY github_commits_count DESC;
```

### 5. Users who use multiple tools (multi-tool adopters)
```sql
SELECT canonical_id, full_name,
       (CASE WHEN uses_openai THEN 1 ELSE 0 END +
        CASE WHEN uses_cursor THEN 1 ELSE 0 END +
        CASE WHEN uses_github THEN 1 ELSE 0 END +
        CASE WHEN uses_agent THEN 1 ELSE 0 END) AS tools_used
FROM v_tool_adoption
HAVING tools_used >= 2
ORDER BY tools_used DESC;
```

### 6. User activity timeline (daily heatmap)
```sql
SELECT activity_date, openai_tokens, cursor_tokens, github_commits, agent_interactions
FROM v_user_activity_timeline
WHERE github_login = 'krishna'
  AND activity_date >= CURRENT_DATE - INTERVAL '14 days'
ORDER BY activity_date;
```
