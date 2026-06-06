# Example Queries — AI Governance

## Purpose
Canonical SQL patterns for answering governance, risk, and compliance questions.

## Example Queries

### 1. Total AI spend by provider
```sql
SELECT provider, SUM(total_cost_usd) AS cost, SUM(total_tokens) AS tokens, SUM(session_count) AS sessions
FROM m_governance_daily
GROUP BY provider
ORDER BY cost DESC;
```

### 2. Cost by risk tier
```sql
SELECT risk_tier, SUM(total_cost_usd) AS cost, SUM(session_count) AS sessions
FROM m_governance_daily
GROUP BY risk_tier
ORDER BY cost DESC;
```

### 3. Policy violations by severity
```sql
SELECT severity, SUM(violation_count) AS violations, SUM(warning_count) AS warnings
FROM m_policy_events_daily
GROUP BY severity
ORDER BY violations DESC;
```

### 4. Open (unresolved) policy violations
```sql
SELECT event_id, timestamp, user_email, policy_name, severity, reason
FROM ai_policy_events
WHERE remediation_status = 'open'
ORDER BY timestamp DESC;
```

### 5. Approval summary by risk tier
```sql
SELECT risk_tier, SUM(approved_count) AS approved, SUM(denied_count) AS denied, SUM(pending_count) AS pending
FROM m_approval_events_daily
GROUP BY risk_tier;
```

### 6. Registered use cases
```sql
SELECT use_case_id, use_case_name, owner, business_unit, risk_tier, status
FROM ai_use_case_registry
WHERE status = 'active'
ORDER BY risk_tier DESC, use_case_name;
```

### 7. Approved model inventory
```sql
SELECT model_id, provider, model_name, model_tier, cost_per_1k_input_tokens, cost_per_1k_output_tokens
FROM ai_model_inventory
WHERE approved_for_use = TRUE
ORDER BY provider, model_name;
```

### 8. Claude cost by model this week
```sql
SELECT model, SUM(total_cost_usd) AS cost, SUM(total_tokens) AS tokens
FROM m_claude_usage_daily
WHERE period_start >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY model
ORDER BY cost DESC;
```

### 9. Claude cache savings estimate
```sql
SELECT SUM(cache_read_tokens) * 0.003 / 1000 AS cache_savings_usd
FROM m_claude_usage_daily
WHERE period_start >= CURRENT_DATE - INTERVAL '7 days';
```

### 10. Sensitive data incidents
```sql
SELECT timestamp, user_email, tool, model, prompt_preview, sensitive_data_types
FROM ai_prompt_audit
WHERE sensitive_data_detected = TRUE
ORDER BY timestamp DESC
LIMIT 20;
```

### 11. High-risk sessions trend
```sql
SELECT period_start, SUM(high_risk_sessions) AS high_risk, SUM(session_count) AS total_sessions
FROM m_governance_daily
WHERE period_start >= CURRENT_DATE - INTERVAL '14 days'
GROUP BY period_start
ORDER BY period_start;
```

### 12. Governance cost trend (daily)
```sql
SELECT period_start, provider, SUM(total_cost_usd) AS cost
FROM m_governance_daily
WHERE period_start >= CURRENT_DATE - INTERVAL '14 days'
GROUP BY period_start, provider
ORDER BY period_start;
```
