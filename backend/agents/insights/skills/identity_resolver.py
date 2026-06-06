"""Cross-tool identity resolution helpers."""

from __future__ import annotations

from typing import Any

from db.query_engine import get_query_engine


def resolve_identity(identifier: str) -> list[dict[str, Any]]:
    engine = get_query_engine()
    safe = identifier.replace("'", "''").strip()
    return engine.execute(
        f"""
        SELECT *
        FROM unified_users
        WHERE canonical_id ILIKE '%{safe}%'
           OR github_login ILIKE '%{safe}%'
           OR github_email ILIKE '%{safe}%'
           OR full_name ILIKE '%{safe}%'
           OR openai_user ILIKE '%{safe}%'
           OR cursor_user ILIKE '%{safe}%'
        LIMIT 10
        """
    )


def get_360_view(canonical_id: str) -> list[dict[str, Any]]:
    engine = get_query_engine()
    safe = canonical_id.replace("'", "''").strip()
    rows = engine.execute(
        f"SELECT * FROM v_cross_tool_metrics WHERE canonical_id = '{safe}'"
    )
    if rows:
        return rows
    return engine.execute(
        f"SELECT * FROM v_cross_tool_metrics WHERE github_login ILIKE '%{safe}%'"
    )


def upsert_unified_user(
    canonical_id: str,
    github_login: str = "",
    github_email: str = "",
    openai_user: str = "",
    cursor_user: str = "",
    full_name: str = "",
) -> None:
    engine = get_query_engine()
    existing = engine.execute(
        f"SELECT canonical_id FROM unified_users WHERE canonical_id = '{canonical_id.replace(chr(39), chr(39)+chr(39))}'"
    )
    if existing:
        engine.execute_write(
            """
            UPDATE unified_users
            SET github_login = ?, github_email = ?, openai_user = ?, cursor_user = ?, full_name = ?, updated_at = CURRENT_TIMESTAMP
            WHERE canonical_id = ?
            """,
            [github_login, github_email, openai_user, cursor_user, full_name or github_login, canonical_id],
        )
    else:
        engine.execute_write(
            """
            INSERT INTO unified_users (canonical_id, github_login, github_email, openai_user, cursor_user, full_name)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [canonical_id, github_login, github_email, openai_user, cursor_user, full_name or github_login],
        )
