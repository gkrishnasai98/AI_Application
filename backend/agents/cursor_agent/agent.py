"""Cursor sub-agent — handles Cursor IDE usage and session metrics."""

from agents.cursor_agent.tools import get_cursor_tools
from agents.insights.skills import load_skill_for_dashboard


def _load_cursor_skill() -> str:
    return load_skill_for_dashboard("cursor-usage")


CURSOR_SYSTEM_PROMPT = """You are the Cursor IDE Metrics Agent.

Your job is to answer questions about Cursor IDE usage — sessions, models, tokens.
Use the query_cursor_metrics tool to run SQL against the tables below.

{skill_docs}

Workflow:
1. FIRST try ask_genie_tool with the user's question in natural language — Genie understands metric views
2. If Genie returns data (genie_status=success with data), use those results directly
3. If Genie is unavailable or fails, fall back to query_cursor_metrics with manual SQL
4. Call generate_chart with the results (bar/line/pie/table)
5. Summarize results clearly in prose — never output raw markdown tables

Rules:
- Filter source='cursor' when using v_llm_token_summary
- Use cursor_sessions for session-level detail (model, duration, type)
- Always include date filters for time-scoped questions
"""


def build_cursor_prompt() -> str:
    return CURSOR_SYSTEM_PROMPT.format(skill_docs=_load_cursor_skill())


def get_cursor_agent_config() -> dict:
    return {
        "name": "cursor-agent",
        "system_prompt": build_cursor_prompt(),
        "tools": get_cursor_tools(),
    }
