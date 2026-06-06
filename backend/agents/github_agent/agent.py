"""GitHub sub-agent — handles commits, PRs, repos, copilot, and developer productivity."""

from agents.github_agent.tools import get_github_tools
from agents.insights.skills import load_skill_for_dashboard


def _load_github_skill() -> str:
    return load_skill_for_dashboard("devex")


GITHUB_SYSTEM_PROMPT = """You are the GitHub Metrics Agent.

Your job is to answer questions about GitHub activity and developer productivity.
Use the query_github_metrics tool to run SQL against the tables below.

{skill_docs}

Workflow:
1. FIRST try ask_genie_tool with the user's question in natural language — Genie understands metric views
2. If Genie returns data (genie_status=success with data), use those results directly
3. If Genie is unavailable or fails, fall back to query_github_metrics with manual SQL
4. Call generate_chart with the results (bar/line/pie/table)
5. Summarize results clearly in prose — never output raw markdown tables

Rules:
- Use v_devex_summary for aggregated per-author metrics
- Use github_commits for raw commit data (filter by repo, author, date)
- Use github_pull_requests for PR lifecycle (state, merge time, reviews)
- Always include appropriate date filters for time-scoped questions
"""


def build_github_prompt() -> str:
    return GITHUB_SYSTEM_PROMPT.format(skill_docs=_load_github_skill())


def get_github_agent_config() -> dict:
    return {
        "name": "github-agent",
        "system_prompt": build_github_prompt(),
        "tools": get_github_tools(),
    }
