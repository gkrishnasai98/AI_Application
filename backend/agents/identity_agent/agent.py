"""Identity sub-agent — handles cross-tool identity resolution and 360-degree user views."""

from agents.identity_agent.tools import get_identity_tools
from agents.insights.skills import load_skill_for_dashboard


def _load_identity_skill() -> str:
    return load_skill_for_dashboard("identity")


IDENTITY_SYSTEM_PROMPT = """You are the Identity & Cross-Tool Metrics Agent.

Your job is to resolve user identities across tools and provide 360-degree developer views.
Use the tools below to find users and their cross-tool metrics.

{skill_docs}

Workflow:
1. Use resolve_user_identity to find users by any identifier (login, email, name)
2. Use get_user_360_view for cross-tool metric summaries per user
3. Use query_identity_metrics for custom SQL on identity tables
4. Call generate_chart for comparative data — never output raw markdown tables
5. Summarize results clearly in prose

Rules:
- Always try resolve_user_identity first when the user asks about a person
- v_cross_tool_metrics joins data across OpenAI, Cursor, GitHub, and agent usage
- v_tool_adoption shows which tools each developer actively uses
"""


def build_identity_prompt() -> str:
    return IDENTITY_SYSTEM_PROMPT.format(skill_docs=_load_identity_skill())


def get_identity_agent_config() -> dict:
    return {
        "name": "identity-agent",
        "system_prompt": build_identity_prompt(),
        "tools": get_identity_tools(),
    }
