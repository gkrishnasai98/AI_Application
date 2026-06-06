"""GitHub API collector for repos, commits, and pull requests."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx

from config import get_settings
from db.query_engine import get_query_engine


async def _github_get(client: httpx.AsyncClient, path: str) -> Any:
    response = await client.get(f"https://api.github.com{path}")
    if response.status_code == 404:
        return None
    if response.status_code == 401:
        raise PermissionError(
            "GitHub rejected GITHUB_TOKEN (401 Unauthorized). "
            "Create a valid PAT at GitHub → Settings → Developer settings → Personal access tokens."
        )
    response.raise_for_status()
    return response.json()


async def collect_github_data(max_repos: int = 10) -> dict[str, Any]:
    settings = get_settings()
    token = (settings.github_token or "").strip()
    if not token or token in ("ghp_...", "ghp_", "github_pat_..."):
        return {
            "status": "skipped",
            "reason": "GITHUB_TOKEN not configured (still placeholder in .env)",
            "rows": 0,
        }

    engine = get_query_engine()
    for table in ("github_commits", "github_pull_requests", "github_repos", "github_copilot_seats", "unified_users"):
        engine.clear_table(table)

    headers = {
        "Authorization": f"Bearer {settings.github_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    commit_rows: list[tuple[Any, ...]] = []
    pr_rows: list[tuple[Any, ...]] = []
    repo_rows: list[tuple[Any, ...]] = []
    seen_users: set[str] = set()

    user_emails: dict[str, str] = {}

    async with httpx.AsyncClient(timeout=60.0, headers=headers) as client:
        try:
            user = await _github_get(client, "/user")
        except PermissionError as exc:
            return {"status": "error", "reason": str(exc), "rows": 0}
        except httpx.HTTPError as exc:
            return {"status": "error", "reason": str(exc), "rows": 0}
        if user:
            login = user.get("login", "")
            seen_users.add(login)
            if user.get("email"):
                user_emails[login] = user["email"]
            else:
                # Try /user/emails for the primary verified email
                try:
                    emails_resp = await _github_get(client, "/user/emails")
                    if isinstance(emails_resp, list):
                        for em in emails_resp:
                            if em.get("primary") and em.get("verified"):
                                user_emails[login] = em["email"]
                                break
                except Exception:
                    pass

        repos = await _github_get(client, f"/user/repos?per_page={max_repos}&sort=updated")
        if not repos:
            repos = []

        for repo in repos[:max_repos]:
            full_name = repo.get("full_name", "")
            repo_rows.append(
                (
                    full_name,
                    repo.get("owner", {}).get("login"),
                    repo.get("language"),
                    repo.get("stargazers_count", 0),
                    repo.get("forks_count", 0),
                    repo.get("created_at"),
                    repo.get("pushed_at"),
                )
            )

            commits = await _github_get(client, f"/repos/{full_name}/commits?per_page=100")
            if commits:
                for commit in commits:
                    sha = commit.get("sha")
                    commit_data = commit.get("commit", {})
                    author = commit.get("author") or {}
                    login = author.get("login") or commit_data.get("author", {}).get("name")
                    email = commit_data.get("author", {}).get("email")
                    if login:
                        seen_users.add(login)
                    commit_rows.append(
                        (
                            sha,
                            full_name,
                            login,
                            email,
                            commit_data.get("author", {}).get("date"),
                            0,
                            0,
                            (commit_data.get("message") or "")[:500],
                        )
                    )

            pulls = await _github_get(client, f"/repos/{full_name}/pulls?state=all&per_page=50")
            if pulls:
                for pr in pulls:
                    pr_id = f"{full_name}#{pr.get('number')}"
                    author = (pr.get("user") or {}).get("login")
                    if author:
                        seen_users.add(author)
                    pr_rows.append(
                        (
                            pr_id,
                            full_name,
                            pr.get("number"),
                            author,
                            pr.get("created_at"),
                            pr.get("merged_at"),
                            pr.get("state"),
                            pr.get("additions", 0),
                            pr.get("deletions", 0),
                            0,
                            pr.get("comments", 0),
                        )
                    )

    if repo_rows:
        engine.execute_many(
            """
            INSERT INTO github_repos
            (repo_name, owner, language, stars, forks, created_at, pushed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            repo_rows,
        )
    if commit_rows:
        engine.execute_many(
            """
            INSERT INTO github_commits
            (commit_sha, repo, author_login, author_email, commit_date, lines_added, lines_deleted, message)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            commit_rows,
        )
    if pr_rows:
        engine.execute_many(
            """
            INSERT INTO github_pull_requests
            (pr_id, repo, pr_number, author_login, created_at, merged_at, state, additions, deletions, review_count, comments)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            pr_rows,
        )

    await _sync_unified_users_from_github(seen_users, user_emails)

    return {
        "status": "ok",
        "repos": len(repo_rows),
        "commits": len(commit_rows),
        "pull_requests": len(pr_rows),
        "users_discovered": len(seen_users),
    }


async def _sync_unified_users_from_github(logins: set[str], emails: dict[str, str] | None = None) -> None:
    engine = get_query_engine()
    emails = emails or {}
    for login in logins:
        if not login:
            continue
        safe_login = login.replace("'", "''")
        existing = engine.execute(
            f"SELECT canonical_id FROM unified_users WHERE github_login = '{safe_login}'"
        )
        if existing:
            continue
        canonical_id = f"gh-{login}"
        email = emails.get(login)
        engine.execute_write(
            """
            INSERT INTO unified_users (canonical_id, github_login, github_email, openai_user, cursor_user, full_name)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [canonical_id, login, email, email or login, login, login],
        )
