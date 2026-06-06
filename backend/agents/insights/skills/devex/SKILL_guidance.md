---
name: devex
description: >
  SQL guidance for developer experience metrics: GitHub commits, pull requests,
  code velocity, PR cycle time, and contributor productivity. Use when the user
  asks about commits, PRs, developer productivity, code review, merge time, or
  GitHub activity.
  Do NOT use for OpenAI token usage, Cursor sessions, governance, or identity.
metadata:
  dashboard_types: "analytics,devex"
  triggers: "github,commits,pull request,pr,merge,code review,developer,productivity,code velocity,lines added,cycle time,contributor"
---

## Dashboard Overview

Measures developer productivity and code delivery velocity through GitHub data. Covers commit volume, lines changed, pull request lifecycle (open → review → merge), and per-developer throughput. Used by engineering leads to understand team output, review bottlenecks, and delivery pace.

## Metric Definitions

### Commit Volume
- **Definition:** Number of commits pushed to tracked repositories.
- **Tables:** `github_commits`, `v_devex_summary`, `m_devex_daily`
- **Grain:** Per author, per day

### Lines Changed
- **Definition:** Lines added and deleted per commit — indicates code volume.
- **Tables:** `github_commits`, `v_devex_summary`
- **Measures:** `lines_added`, `lines_deleted`

### Pull Request Count
- **Definition:** PRs opened, and how many were merged.
- **Tables:** `github_pull_requests`, `v_devex_summary`
- **Measures:** `total_prs`, `merged_prs`

### PR Cycle Time
- **Definition:** Average hours from PR open to merge. Lower is faster delivery.
- **Tables:** `v_devex_summary.avg_pr_merge_hours`, `m_devex_daily.avg_pr_cycle_hours`
- **Unit:** Hours

### Review Turnaround
- **Definition:** Time from PR open to first review. Indicates review bottleneck.
- **Tables:** `m_devex_daily.review_turnaround_hours`
- **Unit:** Hours

## Rules

- **PR merge time is in HOURS** — `avg_pr_merge_hours` and `avg_pr_cycle_hours` are already in hours. Divide by 24 for days.
- **State values:** `github_pull_requests.state` is one of `open`, `closed`, `merged`.
- **merged_at** is NULL for unmerged PRs — filter `WHERE merged_at IS NOT NULL` for merged-only.
- **commit_date** is a TIMESTAMP — use `DATE_TRUNC('day', commit_date)` for daily grouping.
- **author_login** is the GitHub username — consistent across commits and PRs.
- **Use v_devex_summary** for aggregated per-author totals (avoids double-counting from joins).
- **Use m_devex_daily** for time-series trends (pre-aggregated by day).

## Table Selection Guide

- **"Top contributors?"** → `v_devex_summary` ordered by `total_commits` DESC
- **"PR merge speed?"** → `v_devex_summary.avg_pr_merge_hours` or `m_devex_daily.avg_pr_cycle_hours`
- **"Recent commits?"** → `github_commits` ordered by `commit_date` DESC
- **"PRs waiting for review?"** → `github_pull_requests WHERE state = 'open'`
- **"Code volume trend?"** → `m_devex_daily` with `commits`, `prs_opened`, `prs_merged`
- **"Who merged the most PRs?"** → `v_devex_summary` ordered by `merged_prs` DESC

## Related Metrics

- Per-developer cross-tool view is in `v_cross_tool_metrics` (joins GitHub + OpenAI + Cursor)
- Tool adoption by developer is in `v_tool_adoption`
- Agent interaction data (Langfuse) can correlate with commit patterns
