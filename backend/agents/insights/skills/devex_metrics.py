"""DevEx metrics skill helpers."""

from db.query_engine import get_query_engine


def get_devex_leaderboard(limit: int = 10) -> list[dict]:
    engine = get_query_engine()
    return engine.execute(
        f"""
        SELECT * FROM v_devex_summary
        ORDER BY total_commits DESC
        LIMIT {int(limit)}
        """
    )
