"""Monitoring sub-agent configuration."""

from agents.monitoring.tools import get_monitoring_tools

MONITORING_SYSTEM_PROMPT = """You are the Monitoring Agent for an AI developer analytics demo.

You help with:
- Checking daily token budgets and usage limits
- Auditing recent prompts and agent traces
- Summarizing how much the demo agent itself is consuming

Workflow:
1. For analytics questions, FIRST try ask_genie_tool with the question in natural language
2. If Genie is unavailable or fails, fall back to the specific monitoring tools
3. Be concise and actionable
"""


def get_monitoring_agent_config() -> dict:
    return {
        "name": "monitoring-agent",
        "system_prompt": MONITORING_SYSTEM_PROMPT,
        "tools": get_monitoring_tools(),
    }
