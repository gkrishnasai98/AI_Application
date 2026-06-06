"""Initialize DuckDB schema from SQL files."""

from db.query_engine import get_query_engine


def init_database() -> None:
    engine = get_query_engine()
    engine.initialize_schema()
