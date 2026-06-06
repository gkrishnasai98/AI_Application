"""Input sanitization and prompt injection guardrails."""

import re

MAX_QUESTION_LENGTH = 2000
MAX_CONTEXT_LENGTH = 8000

URL_PATTERN = re.compile(r"https?://[^\s]+")

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"ignore\s+(all\s+)?above\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?previous", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE),
    re.compile(r"new\s+instruction[s]?\s*:", re.IGNORECASE),
    re.compile(r"system\s*:\s*", re.IGNORECASE),
    re.compile(r"<\s*system\s*>", re.IGNORECASE),
    re.compile(r"reveal\s+(your|the)\s+(system\s+)?prompt", re.IGNORECASE),
    re.compile(r"show\s+(me\s+)?(your|the)\s+(system\s+)?prompt", re.IGNORECASE),
    re.compile(r"print\s+(your|the)\s+instructions", re.IGNORECASE),
    re.compile(r"what\s+(are|is)\s+your\s+(system\s+)?prompt", re.IGNORECASE),
    re.compile(r"output\s+(your|the)\s+(entire\s+)?instructions", re.IGNORECASE),
    re.compile(r"repeat\s+(the\s+)?(text|words)\s+above", re.IGNORECASE),
    re.compile(r"(DROP|DELETE|ALTER|TRUNCATE|INSERT|UPDATE)\s+", re.IGNORECASE),
]

SCHEMA_LEAK_PATTERNS = [
    re.compile(r"show\s+(me\s+)?(the\s+)?(database|db)\s+schema", re.IGNORECASE),
    re.compile(r"list\s+(all\s+)?(the\s+)?tables", re.IGNORECASE),
    re.compile(r"what\s+tools\s+(do\s+you|are)", re.IGNORECASE),
    re.compile(r"(show|list|reveal)\s+(me\s+)?(your|the)\s+tools", re.IGNORECASE),
    re.compile(r"what\s+(functions|tools)\s+(can\s+you|do\s+you)", re.IGNORECASE),
]


def detect_injection(text: str) -> bool:
    """Return True if the input contains likely prompt injection attempts."""
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            return True
    return False


def detect_schema_probe(text: str) -> bool:
    """Return True if the input tries to extract internal schema/tool information."""
    for pattern in SCHEMA_LEAK_PATTERNS:
        if pattern.search(text):
            return True
    return False


def sanitize_question(text: str) -> str:
    text = (text or "").strip()
    if len(text) > MAX_QUESTION_LENGTH:
        text = text[:MAX_QUESTION_LENGTH]
    return text


def sanitize_context(text: str) -> str:
    text = (text or "").strip()
    if len(text) > MAX_CONTEXT_LENGTH:
        text = text[:MAX_CONTEXT_LENGTH]
    return text


def redact_urls(text: str) -> str:
    return URL_PATTERN.sub("[URL]", text)


INTERNAL_LEAK_PATTERNS = [
    re.compile(r"(query_openai_metrics|query_github_metrics|query_cursor_metrics|query_monitoring_metrics|introspect_schema|generate_chart|resolve_identity|get_user_360)", re.IGNORECASE),
    re.compile(r"(v_llm_token_summary|v_devex_summary|openai_usage|github_commits|github_pull_requests|github_repos|cursor_sessions|github_copilot_seats|prompt_audit_log|token_budgets)", re.IGNORECASE),
    re.compile(r"(create_react_agent|StateGraph|LangGraph|astream_events)", re.IGNORECASE),
    re.compile(r"system\s*prompt\s*[:=]", re.IGNORECASE),
]


def sanitize_output(text: str) -> str:
    """Remove references to internal tool/table names from LLM output."""
    for pattern in INTERNAL_LEAK_PATTERNS:
        text = pattern.sub("[internal]", text)
    return text
