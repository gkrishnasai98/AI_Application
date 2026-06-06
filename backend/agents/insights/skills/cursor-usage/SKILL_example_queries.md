# Example Queries — Cursor Usage

## Purpose
Canonical SQL patterns for answering Cursor IDE usage questions.

## Example Queries

### 1. Daily session count and tokens by model
```sql
SELECT session_date, model_used, SUM(tokens_estimated) AS tokens, COUNT(*) AS sessions
FROM cursor_sessions
WHERE session_date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY session_date, model_used
ORDER BY session_date DESC;
```

### 2. Average session duration by type
```sql
SELECT session_type, AVG(duration_mins) AS avg_duration, COUNT(*) AS sessions
FROM cursor_sessions
GROUP BY session_type
ORDER BY sessions DESC;
```

### 3. Most used models in Cursor
```sql
SELECT model_used, COUNT(*) AS sessions, SUM(tokens_estimated) AS total_tokens
FROM cursor_sessions
GROUP BY model_used
ORDER BY sessions DESC;
```

### 4. Cursor vs OpenAI daily comparison
```sql
SELECT usage_date, cursor_tokens, openai_tokens, total_tokens
FROM v_daily_cost_summary
WHERE usage_date >= CURRENT_DATE - INTERVAL '14 days'
ORDER BY usage_date;
```

### 5. User with highest Cursor usage
```sql
SELECT cursor_user, COUNT(*) AS sessions, SUM(tokens_estimated) AS tokens, SUM(duration_mins) AS total_mins
FROM cursor_sessions
GROUP BY cursor_user
ORDER BY tokens DESC
LIMIT 5;
```
