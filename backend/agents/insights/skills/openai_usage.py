"""OpenAI usage skill helpers."""

from db.query_engine import get_query_engine


def get_openai_summary(days: int = 30) -> list[dict]:
    engine = get_query_engine()
    return engine.execute(
        f"""
        SELECT model, SUM(total_tokens) AS tokens, SUM(cost_usd) AS cost, SUM(requests) AS requests
        FROM openai_usage
        WHERE usage_date >= CURRENT_DATE - INTERVAL '{int(days)} days'
        GROUP BY model
        ORDER BY tokens DESC
        """
    )
