"""SQL guardrail — only allow safe read-only queries."""

import re

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(DROP|DELETE|ALTER|TRUNCATE|INSERT|UPDATE|CREATE|GRANT|REVOKE|EXEC|EXECUTE|ATTACH|DETACH|COPY|EXPORT)\b",
    re.IGNORECASE,
)

FORBIDDEN_PATTERNS = [
    re.compile(r";\s*\w", re.IGNORECASE),  # multiple statements
    re.compile(r"--"),  # SQL comments (potential obfuscation)
    re.compile(r"/\*"),  # block comments
]


def validate_sql(sql: str) -> tuple[bool, str]:
    """Validate that a SQL string is a safe read-only query.

    Returns (is_safe, error_message).
    """
    stripped = sql.strip()

    if not stripped.upper().startswith("SELECT"):
        return False, "Only SELECT queries are allowed."

    match = FORBIDDEN_KEYWORDS.search(stripped)
    if match:
        return False, f"Forbidden SQL operation: {match.group()}"

    for pattern in FORBIDDEN_PATTERNS:
        if pattern.search(stripped):
            return False, "Query contains disallowed syntax."

    return True, ""
