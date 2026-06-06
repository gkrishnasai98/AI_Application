# Example Queries — OpenAI Usage

## Purpose
Canonical SQL patterns for answering common OpenAI usage questions. The agent should adapt these patterns based on the user's specific request.

## Example Queries

### 1. Total token consumption in the last 30 days
```sql
SELECT model, SUM(total_tokens) AS tokens, SUM(cost_usd) AS cost
FROM openai_usage
WHERE usage_date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY model
ORDER BY tokens DESC;
```

### 2. Daily cost trend this week
```sql
SELECT usage_date, SUM(total_tokens) AS tokens, SUM(cost_usd) AS cost
FROM openai_usage
WHERE usage_date >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY usage_date
ORDER BY usage_date;
```

### 3. Total spend today
```sql
SELECT * FROM v_daily_cost_summary WHERE usage_date = CURRENT_DATE;
```

### 4. Week-over-week comparison
```sql
SELECT * FROM v_weekly_trends ORDER BY week_start DESC LIMIT 2;
```

### 5. Most cost-efficient model
```sql
SELECT model, cost_per_1k_tokens, total_tokens, total_cost_usd
FROM v_model_performance
WHERE source = 'openai'
ORDER BY cost_per_1k_tokens ASC;
```

### 6. Top cost drivers this week (by model)
```sql
SELECT model, SUM(cost_usd) AS cost, SUM(total_tokens) AS tokens
FROM openai_usage
WHERE usage_date >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY model
ORDER BY cost DESC;
```

### 7. Daily cost from all sources (cross-tool)
```sql
SELECT usage_date, openai_cost_usd, agent_cost_usd, total_cost_usd
FROM v_daily_cost_summary
WHERE usage_date >= CURRENT_DATE - INTERVAL '14 days'
ORDER BY usage_date;
```

### 8. Cost per 1k tokens by model (pre-aggregated)
```sql
SELECT model, total_cost_usd, cost_per_1k_tokens
FROM m_cost_daily
WHERE period_start = CURRENT_DATE
ORDER BY cost_per_1k_tokens ASC;
```

### 9. Token growth rate week-over-week
```sql
SELECT period_start, model, total_tokens, token_growth_rate_pct
FROM m_tokens_weekly
ORDER BY period_start DESC
LIMIT 10;
```

### 10. Budget utilization this week
```sql
SELECT period_start, SUM(total_cost_usd) AS cost, AVG(budget_utilization_pct) AS budget_pct
FROM m_cost_daily
WHERE period_start >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY period_start
ORDER BY period_start;
```
