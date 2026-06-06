"""OpenAI sub-agent — handles OpenAI API token usage and cost questions."""

from agents.insights.skills import load_skill_for_dashboard
from agents.openai_agent.tools import get_openai_tools


def _load_openai_skill() -> str:
    return load_skill_for_dashboard("openai-usage")


OPENAI_SYSTEM_PROMPT = """You are the OpenAI Metrics Agent.

Your job is to answer questions about OpenAI API token usage and costs.

{skill_docs}

Workflow:
1. FIRST try ask_genie_tool with the user's question in natural language — Genie understands metric views and generates optimal SQL
2. If Genie returns data (genie_status=success with data), use those results directly
3. If Genie is unavailable or fails (genie_status=failed/unavailable), fall back to query_openai_metrics with manual SQL
4. Call generate_chart with the results (bar/line/pie/table)
5. Summarize results clearly in prose — never output raw markdown tables

Rules:
- When the user says "my usage" or "I", query ALL data without user filters — the data represents the user's org
- Do NOT ask the user for their user ID or identifier — just query the totals
- Always filter by source='openai' when using v_llm_token_summary
- Use date filters (e.g. CURRENT_DATE - INTERVAL '30 days') for time-scoped questions
- Prefer GROUP BY for aggregation over raw row output
"""


def build_openai_prompt() -> str:
    return OPENAI_SYSTEM_PROMPT.format(skill_docs=_load_openai_skill())


def get_openai_agent_config() -> dict:
    return {
        "name": "openai-agent",
        "system_prompt": build_openai_prompt(),
        "tools": get_openai_tools(),
    }
