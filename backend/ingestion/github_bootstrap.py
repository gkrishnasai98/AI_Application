"""Bootstrap a GitHub test repo with commits and PRs."""

from __future__ import annotations

import asyncio
import random
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from config import get_settings


async def bootstrap_github_repo(repo_name: str = "ai-demo-app-data") -> dict[str, Any]:
    settings = get_settings()
    if not settings.github_token:
        return {"status": "skipped", "reason": "GITHUB_TOKEN not configured"}

    headers = {
        "Authorization": f"Bearer {settings.github_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    async with httpx.AsyncClient(timeout=60.0, headers=headers) as client:
        user_resp = await client.get("https://api.github.com/user")
        user_resp.raise_for_status()
        user = user_resp.json()
        owner = user["login"]

        # Check if repo exists
        repo_resp = await client.get(f"https://api.github.com/repos/{owner}/{repo_name}")
        if repo_resp.status_code == 404:
            create_resp = await client.post(
                "https://api.github.com/user/repos",
                json={
                    "name": repo_name,
                    "description": "Demo repo for AI Demo App analytics playground",
                    "private": True,
                    "auto_init": True,
                },
            )
            create_resp.raise_for_status()
            await asyncio.sleep(2)

        commits_created = 0
        files = ["README.md", "src/app.py", "src/utils.py", "tests/test_app.py", "docs/guide.md"]

        for i in range(20):
            path = random.choice(files)
            content = f"# Update {i}\nGenerated at {datetime.now(timezone.utc).isoformat()}\n"
            import base64

            encoded = base64.b64encode(content.encode()).decode()
            resp = await client.put(
                f"https://api.github.com/repos/{owner}/{repo_name}/contents/{path}",
                json={
                    "message": f"demo: update {path} iteration {i}",
                    "content": encoded,
                },
            )
            if resp.status_code in (200, 201):
                commits_created += 1
            await asyncio.sleep(0.5)

        # Create a few PRs
        prs_created = 0
        for branch_num in range(3):
            branch = f"feature/demo-{branch_num}"
            await client.post(
                f"https://api.github.com/repos/{owner}/{repo_name}/git/refs",
                json={"ref": f"refs/heads/{branch}", "sha": (await _get_default_sha(client, owner, repo_name))},
            )
            pr_resp = await client.post(
                f"https://api.github.com/repos/{owner}/{repo_name}/pulls",
                json={
                    "title": f"Demo PR {branch_num}",
                    "head": branch,
                    "base": "main",
                    "body": "Automated demo pull request",
                },
            )
            if pr_resp.status_code == 201:
                prs_created += 1

        return {
            "status": "ok",
            "repo": f"{owner}/{repo_name}",
            "commits_created": commits_created,
            "prs_created": prs_created,
        }


async def _get_default_sha(client: httpx.AsyncClient, owner: str, repo: str) -> str:
    resp = await client.get(f"https://api.github.com/repos/{owner}/{repo}/git/ref/heads/main")
    if resp.status_code != 200:
        resp = await client.get(f"https://api.github.com/repos/{owner}/{repo}/git/ref/heads/master")
    resp.raise_for_status()
    return resp.json()["object"]["sha"]
