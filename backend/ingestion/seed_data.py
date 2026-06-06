"""Deterministic synthetic data generator for demo purposes.

Generates realistic data across all 8 tables so the UI displays
meaningful metrics without requiring live API credentials.
"""

from __future__ import annotations

import hashlib
import random
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from db.query_engine import get_query_engine

SEED_RNG = random.Random(42)

DEVELOPERS = [
    {
        "canonical_id": "dev-krishna",
        "github_login": "krishna-demo",
        "github_email": "krishna@company.dev",
        "openai_user": "user-krishna",
        "cursor_user": "krishna-local",
        "full_name": "Krishna Patel",
    },
    {
        "canonical_id": "dev-sarah",
        "github_login": "sarah-chen",
        "github_email": "sarah.chen@company.dev",
        "openai_user": "user-sarah",
        "cursor_user": "sarah-local",
        "full_name": "Sarah Chen",
    },
    {
        "canonical_id": "dev-marcus",
        "github_login": "marcus-johnson",
        "github_email": "marcus.j@company.dev",
        "openai_user": "user-marcus",
        "cursor_user": "marcus-local",
        "full_name": "Marcus Johnson",
    },
    {
        "canonical_id": "dev-aisha",
        "github_login": "aisha-kumar",
        "github_email": "aisha.k@company.dev",
        "openai_user": "user-aisha",
        "cursor_user": "aisha-local",
        "full_name": "Aisha Kumar",
    },
    {
        "canonical_id": "dev-alex",
        "github_login": "alex-rivera",
        "github_email": "alex.r@company.dev",
        "openai_user": "user-alex",
        "cursor_user": "alex-local",
        "full_name": "Alex Rivera",
    },
]

OPENAI_MODELS = [
    {"name": "gpt-4o", "cost_per_1k_input": 0.0025, "cost_per_1k_output": 0.01},
    {"name": "gpt-4o-mini", "cost_per_1k_input": 0.00015, "cost_per_1k_output": 0.0006},
    {"name": "gpt-3.5-turbo", "cost_per_1k_input": 0.0005, "cost_per_1k_output": 0.0015},
    {"name": "o1", "cost_per_1k_input": 0.015, "cost_per_1k_output": 0.06},
]

CURSOR_MODELS = ["claude-sonnet-4-20250514", "gpt-4o", "claude-3.5-sonnet", "gpt-4o-mini"]

REPOS = [
    ("company/ai-demo-app", "Python", 45, 12),
    ("company/frontend-dashboard", "TypeScript", 128, 34),
    ("company/data-pipeline", "Python", 67, 8),
    ("company/api-gateway", "Go", 234, 56),
    ("company/ml-experiments", "Python", 19, 3),
]

COMMIT_MESSAGES = [
    "feat: add user authentication flow",
    "fix: resolve null pointer in metrics handler",
    "refactor: extract query builder into utility",
    "docs: update API reference for v2 endpoints",
    "feat: implement streaming response parser",
    "fix: correct timezone handling in aggregation",
    "chore: upgrade dependencies to latest",
    "feat: add chart rendering for token usage",
    "fix: handle empty result sets gracefully",
    "refactor: move SQL queries to parameterized format",
    "feat: implement rate limiting middleware",
    "fix: resolve race condition in concurrent writes",
    "feat: add Databricks connector support",
    "test: add integration tests for ingestion",
    "feat: implement identity resolution across tools",
    "fix: correct cost calculation for o1 model",
    "feat: add prompt audit logging",
    "refactor: simplify agent routing logic",
    "feat: implement budget tracking per user",
    "fix: handle API timeout gracefully",
]

PR_TITLES = [
    "Add OpenAI usage tracking dashboard",
    "Implement multi-agent supervisor architecture",
    "Fix token cost calculation for new models",
    "Add GitHub activity ingestion pipeline",
    "Implement Cursor session telemetry",
    "Add identity resolution across dev tools",
    "Refactor query engine for Databricks support",
    "Add rate limiting and budget controls",
    "Implement Langfuse trace collection",
    "Add chart generation for analytics queries",
]


def _date_range(days: int = 30) -> list[date]:
    today = date.today()
    return [today - timedelta(days=i) for i in range(days, 0, -1)]


def _sha(text: str) -> str:
    return hashlib.sha1(text.encode()).hexdigest()


def _generate_openai_usage(days: int = 30) -> list[tuple[Any, ...]]:
    rows = []
    for d in _date_range(days):
        for model_info in OPENAI_MODELS:
            model = model_info["name"]
            base_requests = SEED_RNG.randint(15, 80)
            if model == "gpt-4o":
                base_requests = SEED_RNG.randint(40, 120)
            elif model == "o1":
                base_requests = SEED_RNG.randint(5, 20)

            weekday_boost = 1.3 if d.weekday() < 5 else 0.7
            requests = int(base_requests * weekday_boost)
            prompt_tokens = requests * SEED_RNG.randint(500, 2000)
            completion_tokens = requests * SEED_RNG.randint(200, 800)
            total_tokens = prompt_tokens + completion_tokens
            cost = (
                prompt_tokens / 1000 * model_info["cost_per_1k_input"]
                + completion_tokens / 1000 * model_info["cost_per_1k_output"]
            )
            user = SEED_RNG.choice(DEVELOPERS)["openai_user"]
            rows.append((d, model, requests, prompt_tokens, completion_tokens, total_tokens, round(cost, 6), user))
    return rows


def _generate_github_repos() -> list[tuple[Any, ...]]:
    rows = []
    for repo_name, language, stars, forks in REPOS:
        owner = repo_name.split("/")[0]
        created = datetime.now(timezone.utc) - timedelta(days=SEED_RNG.randint(90, 365))
        pushed = datetime.now(timezone.utc) - timedelta(days=SEED_RNG.randint(0, 5))
        rows.append((repo_name, owner, language, stars, forks, created.isoformat(), pushed.isoformat()))
    return rows


def _generate_github_commits(days: int = 30) -> list[tuple[Any, ...]]:
    rows = []
    for d in _date_range(days):
        num_commits = SEED_RNG.randint(3, 12) if d.weekday() < 5 else SEED_RNG.randint(0, 3)
        for i in range(num_commits):
            dev = SEED_RNG.choice(DEVELOPERS)
            repo = SEED_RNG.choice(REPOS)[0]
            sha = _sha(f"{d}-{i}-{dev['github_login']}-{repo}")
            commit_dt = datetime.combine(d, datetime.min.time()) + timedelta(
                hours=SEED_RNG.randint(8, 20), minutes=SEED_RNG.randint(0, 59)
            )
            lines_added = SEED_RNG.randint(5, 300)
            lines_deleted = SEED_RNG.randint(0, 100)
            message = SEED_RNG.choice(COMMIT_MESSAGES)
            rows.append((
                sha, repo, dev["github_login"], dev["github_email"],
                commit_dt.isoformat(), lines_added, lines_deleted, message,
            ))
    return rows


def _generate_github_prs(days: int = 30) -> list[tuple[Any, ...]]:
    rows = []
    dates = _date_range(days)
    for i in range(40):
        dev = SEED_RNG.choice(DEVELOPERS)
        repo = SEED_RNG.choice(REPOS)[0]
        pr_number = SEED_RNG.randint(100, 500)
        pr_id = f"{repo}#{pr_number}"
        created_date = SEED_RNG.choice(dates)
        created_dt = datetime.combine(created_date, datetime.min.time()) + timedelta(
            hours=SEED_RNG.randint(8, 18)
        )
        state = SEED_RNG.choice(["merged", "merged", "merged", "open", "closed"])
        merged_at = None
        if state == "merged":
            merge_hours = SEED_RNG.randint(2, 72)
            merged_at = (created_dt + timedelta(hours=merge_hours)).isoformat()
            state = "closed"
        additions = SEED_RNG.randint(10, 500)
        deletions = SEED_RNG.randint(5, 200)
        review_count = SEED_RNG.randint(1, 5)
        comments = SEED_RNG.randint(0, 12)
        rows.append((
            pr_id, repo, pr_number, dev["github_login"],
            created_dt.isoformat(), merged_at, state,
            additions, deletions, review_count, comments,
        ))
    return rows


def _generate_copilot_seats() -> list[tuple[Any, ...]]:
    rows = []
    editors = ["vscode", "cursor", "jetbrains", "neovim"]
    for dev in DEVELOPERS:
        last_activity = datetime.now(timezone.utc) - timedelta(hours=SEED_RNG.randint(1, 48))
        editor = SEED_RNG.choice(editors)
        rows.append((
            dev["github_login"], "company", last_activity.isoformat(),
            "business", editor, editor, True,
        ))
    for extra in ["intern-1", "intern-2", "contractor-1"]:
        last_activity = datetime.now(timezone.utc) - timedelta(days=SEED_RNG.randint(5, 30))
        rows.append((
            extra, "company", last_activity.isoformat(),
            "business", "vscode", "vscode", SEED_RNG.choice([True, False]),
        ))
    return rows


def _generate_cursor_sessions(days: int = 30) -> list[tuple[Any, ...]]:
    rows = []
    session_idx = 0
    for d in _date_range(days):
        num_sessions = SEED_RNG.randint(5, 15) if d.weekday() < 5 else SEED_RNG.randint(1, 5)
        for _ in range(num_sessions):
            session_idx += 1
            dev = SEED_RNG.choice(DEVELOPERS)
            model = SEED_RNG.choice(CURSOR_MODELS)
            tokens = SEED_RNG.randint(2000, 50000)
            duration = SEED_RNG.randint(5, 120)
            session_type = SEED_RNG.choice(["chat", "chat", "composer", "edit", "autocomplete"])
            rows.append((
                f"seed-cursor-{session_idx}", d, model, tokens,
                duration, session_type, dev["cursor_user"],
            ))
    return rows


def _generate_langfuse_traces(days: int = 30) -> list[tuple[Any, ...]]:
    rows = []
    models = ["gpt-4o", "gpt-4o-mini"]
    for d in _date_range(days):
        num_traces = SEED_RNG.randint(3, 10) if d.weekday() < 5 else SEED_RNG.randint(1, 4)
        for i in range(num_traces):
            trace_id = str(uuid.UUID(int=SEED_RNG.getrandbits(128)))
            ts = datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc) + timedelta(
                hours=SEED_RNG.randint(8, 22), minutes=SEED_RNG.randint(0, 59)
            )
            user = SEED_RNG.choice(DEVELOPERS)["canonical_id"]
            model = SEED_RNG.choice(models)
            prompt_tokens = SEED_RNG.randint(500, 5000)
            completion_tokens = SEED_RNG.randint(200, 2000)
            total = prompt_tokens + completion_tokens
            latency = SEED_RNG.randint(800, 8000)
            cost = total / 1000 * 0.005
            tool_calls = SEED_RNG.randint(1, 5)
            prompt_preview = SEED_RNG.choice([
                "What is my OpenAI spend this month?",
                "Show me GitHub commit activity for the team",
                "How many Cursor sessions were there last week?",
                "Who are the top contributors?",
                "What models are being used most?",
            ])
            rows.append((
                trace_id, ts.isoformat(), user, model,
                prompt_tokens, completion_tokens, total,
                latency, round(cost, 6), tool_calls, prompt_preview,
            ))
    return rows


def _generate_unified_users() -> list[tuple[Any, ...]]:
    rows = []
    for dev in DEVELOPERS:
        rows.append((
            dev["canonical_id"], dev["github_login"], dev["github_email"],
            dev["openai_user"], dev["cursor_user"], dev["full_name"],
        ))
    return rows


def seed_all_tables(force: bool = False) -> dict[str, Any]:
    """Generate and insert synthetic data into DuckDB tables.

    By default only fills tables that are empty (fallback mode).
    Set force=True to clear and re-seed all tables unconditionally.
    """
    engine = get_query_engine()

    tables = [
        "openai_usage", "github_commits", "github_pull_requests",
        "github_repos", "github_copilot_seats", "cursor_sessions",
        "langfuse_traces", "unified_users",
    ]

    if force:
        for table in tables:
            engine.clear_table(table)

    def _is_empty(table: str) -> bool:
        result = engine.execute(f"SELECT COUNT(*) AS cnt FROM {table}")
        return result[0]["cnt"] == 0

    seeded_rows: dict[str, int] = {}

    if force or _is_empty("openai_usage"):
        if not force:
            engine.clear_table("openai_usage")
        openai_rows = _generate_openai_usage()
        engine.execute_many(
            "INSERT INTO openai_usage (usage_date, model, requests, prompt_tokens, completion_tokens, total_tokens, cost_usd, openai_user) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            openai_rows,
        )
        seeded_rows["openai_usage"] = len(openai_rows)

    if force or _is_empty("github_repos"):
        if not force:
            engine.clear_table("github_repos")
        repo_rows = _generate_github_repos()
        engine.execute_many(
            "INSERT INTO github_repos (repo_name, owner, language, stars, forks, created_at, pushed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            repo_rows,
        )
        seeded_rows["github_repos"] = len(repo_rows)

    if force or _is_empty("github_commits"):
        if not force:
            engine.clear_table("github_commits")
        commit_rows = _generate_github_commits()
        engine.execute_many(
            "INSERT INTO github_commits (commit_sha, repo, author_login, author_email, commit_date, lines_added, lines_deleted, message) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            commit_rows,
        )
        seeded_rows["github_commits"] = len(commit_rows)

    if force or _is_empty("github_pull_requests"):
        if not force:
            engine.clear_table("github_pull_requests")
        pr_rows = _generate_github_prs()
        engine.execute_many(
            "INSERT INTO github_pull_requests (pr_id, repo, pr_number, author_login, created_at, merged_at, state, additions, deletions, review_count, comments) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            pr_rows,
        )
        seeded_rows["github_pull_requests"] = len(pr_rows)

    if force or _is_empty("github_copilot_seats"):
        if not force:
            engine.clear_table("github_copilot_seats")
        copilot_rows = _generate_copilot_seats()
        engine.execute_many(
            "INSERT INTO github_copilot_seats (login, org_name, last_activity_at, plan_type, editor, last_editor_used, is_active) VALUES (?, ?, ?, ?, ?, ?, ?)",
            copilot_rows,
        )
        seeded_rows["github_copilot_seats"] = len(copilot_rows)

    def _cursor_needs_seed() -> bool:
        if _is_empty("cursor_sessions"):
            return True
        result = engine.execute("SELECT COALESCE(SUM(tokens_estimated), 0) AS total FROM cursor_sessions")
        return result[0]["total"] == 0

    if force or _cursor_needs_seed():
        engine.clear_table("cursor_sessions")
        cursor_rows = _generate_cursor_sessions()
        engine.execute_many(
            "INSERT INTO cursor_sessions (session_id, session_date, model_used, tokens_estimated, duration_mins, session_type, cursor_user) VALUES (?, ?, ?, ?, ?, ?, ?)",
            cursor_rows,
        )
        seeded_rows["cursor_sessions"] = len(cursor_rows)

    def _langfuse_needs_seed() -> bool:
        if _is_empty("langfuse_traces"):
            return True
        result = engine.execute("SELECT COALESCE(SUM(total_tokens), 0) AS total FROM langfuse_traces")
        return result[0]["total"] == 0

    if force or _langfuse_needs_seed():
        engine.clear_table("langfuse_traces")
        langfuse_rows = _generate_langfuse_traces()
        engine.execute_many(
            "INSERT INTO langfuse_traces (trace_id, timestamp, user_id, model, prompt_tokens, completion_tokens, total_tokens, latency_ms, cost_usd, tool_calls, prompt_text) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            langfuse_rows,
        )
        seeded_rows["langfuse_traces"] = len(langfuse_rows)

    if force or _is_empty("unified_users"):
        if not force:
            engine.clear_table("unified_users")
        user_rows = _generate_unified_users()
        engine.execute_many(
            "INSERT INTO unified_users (canonical_id, github_login, github_email, openai_user, cursor_user, full_name) VALUES (?, ?, ?, ?, ?, ?)",
            user_rows,
        )
        seeded_rows["unified_users"] = len(user_rows)

    return {
        "status": "ok",
        "tables_seeded": len(seeded_rows),
        "rows": seeded_rows,
    }
