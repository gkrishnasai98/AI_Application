"""Cursor usage skill helpers."""

from db.query_engine import get_query_engine


def get_cursor_summary(days: int = 30) -> list[dict]:
    engine = get_query_engine()
    return engine.execute(
        f"""
        SELECT session_date, model_used, SUM(tokens_estimated) AS tokens, COUNT(*) AS sessions
        FROM cursor_sessions
        WHERE session_date >= CURRENT_DATE - INTERVAL '{int(days)} days'
        GROUP BY session_date, model_used
        ORDER BY session_date DESC
        """
    )
