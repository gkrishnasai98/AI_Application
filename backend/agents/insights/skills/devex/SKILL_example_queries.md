# Example Queries — DevEx / GitHub

## Purpose
Canonical SQL patterns for answering developer productivity and GitHub activity questions.

## Example Queries

### 1. Top contributors by commit count
```sql
SELECT author_login, total_commits, total_prs, merged_prs
FROM v_devex_summary
ORDER BY total_commits DESC
LIMIT 10;
```

### 2. Recent commits across all repos
```sql
SELECT repo, author_login, commit_date, message, lines_added, lines_deleted
FROM github_commits
ORDER BY commit_date DESC
LIMIT 20;
```

### 3. PR merge speed by author
```sql
SELECT author_login, total_prs, merged_prs, avg_pr_merge_hours
FROM v_devex_summary
WHERE merged_prs > 0
ORDER BY avg_pr_merge_hours ASC;
```

### 4. Open PRs waiting for merge
```sql
SELECT repo, pr_number, author_login, created_at, review_count, comments
FROM github_pull_requests
WHERE state = 'open'
ORDER BY created_at ASC;
```

### 5. Daily commit volume this month
```sql
SELECT DATE_TRUNC('day', commit_date)::DATE AS day, COUNT(*) AS commits, SUM(lines_added) AS lines_added
FROM github_commits
WHERE commit_date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE_TRUNC('day', commit_date)::DATE
ORDER BY day;
```

### 6. PR cycle time trend (weekly aggregate)
```sql
SELECT period_start, AVG(avg_pr_cycle_hours) AS avg_cycle_hours, SUM(prs_merged) AS total_merged
FROM m_devex_weekly
ORDER BY period_start DESC
LIMIT 8;
```

### 7. Repos by activity
```sql
SELECT repo, COUNT(*) AS commits, COUNT(DISTINCT author_login) AS contributors
FROM github_commits
WHERE commit_date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY repo
ORDER BY commits DESC;
```

### 8. Developer who merged the most PRs
```sql
SELECT author_login, merged_prs, avg_pr_merge_hours
FROM v_devex_summary
ORDER BY merged_prs DESC
LIMIT 5;
```
