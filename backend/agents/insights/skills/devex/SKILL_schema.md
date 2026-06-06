## Schema

### github_commits

**Description:** Raw commit records from tracked GitHub repositories.
**Grain:** commit (unique commit_sha)

**Dimensions**
- **commit_sha** — unique commit hash (primary key)
- **repo** — repository full name (org/repo)
- **author_login** — GitHub username of the committer
- **author_email** — email address of the committer
- **commit_date** — timestamp of the commit
- **message** — commit message text

**Measures**
- **lines_added** — lines of code added
- **lines_deleted** — lines of code removed

---

### github_pull_requests

**Description:** Pull request lifecycle data from tracked repositories.
**Grain:** pull request (unique pr_id)

**Dimensions**
- **pr_id** — unique PR identifier (primary key)
- **repo** — repository full name
- **pr_number** — PR number within the repo
- **author_login** — GitHub username who opened the PR
- **created_at** — when the PR was opened (TIMESTAMP)
- **merged_at** — when the PR was merged (NULL if not merged)
- **state** — current state: open, closed, or merged

**Measures**
- **additions** — lines added in the PR
- **deletions** — lines removed in the PR
- **review_count** — number of reviews received
- **comments** — number of comments on the PR

---

### github_repos

**Description:** Repository metadata for tracked repos.
**Grain:** repository (unique repo_name)

**Dimensions**
- **repo_name** — full repository name (org/repo)
- **owner** — repository owner
- **language** — primary programming language
- **created_at** — repository creation date
- **pushed_at** — last push timestamp

**Measures**
- **stars** — star count
- **forks** — fork count

---

### v_devex_summary

**Description:** Aggregated developer productivity per author. All-time rollup of commits and PRs.
**Grain:** author (unique author_login)

**Dimensions**
- **author_login** — GitHub username

**Measures**
- **total_commits** — total number of commits
- **total_lines_added** — cumulative lines added
- **total_lines_deleted** — cumulative lines deleted
- **total_prs** — total pull requests (opened)
- **merged_prs** — pull requests that were merged
- **avg_pr_merge_hours** — average hours from PR open to merge

---

### m_devex_daily / m_devex_weekly

**Description:** Pre-computed developer experience aggregates by time period.
**Grain:** author × period

**Dimensions**
- **period_start** — start of time bucket (DATE)
- **author_login** — developer GitHub username

**Measures**
- **commits** — commits in this period
- **prs_opened** — PRs created in this period
- **prs_merged** — PRs merged in this period
- **avg_pr_cycle_hours** — average time from open to merge (hours)
- **avg_lines_per_commit** — code volume per commit
- **review_turnaround_hours** — time to first review (hours)
