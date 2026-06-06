"""DuckDB / Databricks query engine abstraction."""

from __future__ import annotations

import re
from pathlib import Path
from threading import Lock
from typing import Any

import duckdb

from config import get_settings


class QueryEngine:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._lock = Lock()
        self._duck_conn: duckdb.DuckDBPyConnection | None = None

    def initialize_schema(self) -> None:
        if self.settings.data_engine != "duckdb":
            return

        db_path = Path(self.settings.duckdb_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)

        with self._lock:
            self._duck_conn = duckdb.connect(str(db_path))
            schema_sql = (self.settings.sql_dir / "schema.sql").read_text()
            views_sql = (self.settings.sql_dir / "views.sql").read_text()
            self._duck_conn.execute(schema_sql)
            self._duck_conn.execute(views_sql)
            mat_views_path = self.settings.sql_dir / "materialized_views.sql"
            if mat_views_path.exists():
                self._duck_conn.execute(mat_views_path.read_text())

    def _get_duck_conn(self) -> duckdb.DuckDBPyConnection:
        if self._duck_conn is None:
            db_path = Path(self.settings.duckdb_path)
            db_path.parent.mkdir(parents=True, exist_ok=True)
            self._duck_conn = duckdb.connect(str(db_path))
        return self._duck_conn

    def execute(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        if self.settings.data_engine == "duckdb":
            return self._duckdb_execute(sql, params or {})
        return self._databricks_execute(sql, params or {})

    def _duckdb_execute(self, sql: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        self._validate_readonly(sql)
        with self._lock:
            conn = self._get_duck_conn()
            if params:
                result = conn.execute(sql, params)
            else:
                result = conn.execute(sql)
            columns = [desc[0] for desc in result.description]
            rows = result.fetchall()
            return [dict(zip(columns, row)) for row in rows]

    def _qualify_tables_for_databricks(self, sql: str) -> str:
        """Prepend catalog.schema to unqualified table/view references for Databricks."""
        settings = self.settings
        prefix = f"{settings.databricks_catalog}.{settings.databricks_schema}"

        known_tables = [
            "openai_usage", "github_commits", "github_pull_requests",
            "github_repos", "github_copilot_seats", "cursor_sessions",
            "langfuse_traces", "unified_users",
            "claude_usage_events", "ai_use_case_registry", "ai_model_inventory",
            "ai_policy_events", "ai_approval_events", "ai_prompt_audit",
            "v_llm_token_summary", "v_devex_summary", "v_cross_tool_metrics",
            "v_tool_adoption", "v_agent_usage",
            "v_daily_cost_summary", "v_weekly_trends", "v_model_performance",
            "v_user_activity_timeline", "v_cost_breakdown",
            "m_cost_hourly", "m_cost_daily", "m_cost_weekly",
            "m_tokens_hourly", "m_tokens_daily", "m_tokens_weekly",
            "m_performance_hourly", "m_performance_daily", "m_performance_weekly",
            "m_devex_daily", "m_devex_weekly",
            "m_adoption_daily", "m_adoption_weekly",
            "m_governance_daily", "m_governance_weekly",
            "m_claude_usage_daily", "m_claude_usage_weekly",
            "m_policy_events_daily", "m_approval_events_daily",
        ]
        for table in known_tables:
            sql = re.sub(
                rf"\b(?<!\.){table}\b",
                f"{prefix}.{table}",
                sql,
            )
        return sql

    def _databricks_execute(self, sql: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        self._validate_readonly(sql)
        sql = self._qualify_tables_for_databricks(sql)

        try:
            from databricks import sql as dbsql
        except ImportError as exc:
            raise RuntimeError("databricks-sql-connector is required for Databricks mode") from exc

        settings = self.settings
        with dbsql.connect(
            server_hostname=settings.databricks_host.replace("https://", ""),
            http_path=f"/sql/1.0/warehouses/{settings.databricks_warehouse_id}",
            access_token=settings.databricks_token,
        ) as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql, parameters=params or {})
                columns = [col[0] for col in cursor.description]
                rows = cursor.fetchall()
                return [dict(zip(columns, row)) for row in rows]

    def execute_write(self, sql: str, params: list[Any] | None = None) -> int:
        if self.settings.data_engine != "duckdb":
            raise RuntimeError("Write operations only supported in DuckDB mode")

        with self._lock:
            conn = self._get_duck_conn()
            if params:
                conn.execute(sql, params)
            else:
                conn.execute(sql)
            return conn.rowcount if conn.rowcount is not None else 0

    def execute_many(self, sql: str, rows: list[tuple[Any, ...]]) -> int:
        if self.settings.data_engine != "duckdb":
            raise RuntimeError("Write operations only supported in DuckDB mode")

        with self._lock:
            conn = self._get_duck_conn()
            conn.executemany(sql, rows)
            return len(rows)

    def clear_table(self, table_name: str) -> None:
        allowed = {
            "openai_usage",
            "github_commits",
            "github_pull_requests",
            "github_repos",
            "github_copilot_seats",
            "cursor_sessions",
            "langfuse_traces",
            "unified_users",
            "claude_usage_events",
            "ai_use_case_registry",
            "ai_model_inventory",
            "ai_policy_events",
            "ai_approval_events",
            "ai_prompt_audit",
            "m_cost_hourly", "m_cost_daily", "m_cost_weekly",
            "m_tokens_hourly", "m_tokens_daily", "m_tokens_weekly",
            "m_performance_hourly", "m_performance_daily", "m_performance_weekly",
            "m_devex_daily", "m_devex_weekly",
            "m_adoption_daily", "m_adoption_weekly",
            "m_governance_daily", "m_governance_weekly",
            "m_claude_usage_daily", "m_claude_usage_weekly",
            "m_policy_events_daily", "m_approval_events_daily",
        }
        if table_name not in allowed:
            raise ValueError(f"Cannot clear table: {table_name}")
        self.execute_write(f"DELETE FROM {table_name}")

    @staticmethod
    def _validate_readonly(sql: str) -> None:
        forbidden = re.compile(
            r"\b(DROP|DELETE|INSERT|UPDATE|ALTER|CREATE|TRUNCATE|GRANT|REVOKE)\b",
            re.IGNORECASE,
        )
        if forbidden.search(sql):
            raise ValueError("Only read-only SELECT queries are allowed via query_metrics")


_query_engine: QueryEngine | None = None


def get_query_engine() -> QueryEngine:
    global _query_engine
    if _query_engine is None:
        _query_engine = QueryEngine()
        _query_engine.initialize_schema()
    return _query_engine
