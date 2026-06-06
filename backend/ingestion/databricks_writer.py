"""Write ingestion data to Databricks Delta tables via SQL connector."""

from __future__ import annotations

import logging
from typing import Any

from config import get_settings

logger = logging.getLogger(__name__)


def _sql_literal(val: Any) -> str:
    """Convert a Python value to a SQL literal for Databricks."""
    if val is None:
        return "NULL"
    if isinstance(val, bool):
        return "TRUE" if val else "FALSE"
    if isinstance(val, (int, float)):
        return str(val)
    s = str(val).replace("'", "''")
    return f"'{s}'"


def _get_connection():
    """Create a Databricks SQL connection."""
    from databricks import sql as dbsql

    settings = get_settings()
    host = settings.databricks_host.replace("https://", "").replace("http://", "")
    return dbsql.connect(
        server_hostname=host,
        http_path=f"/sql/1.0/warehouses/{settings.databricks_warehouse_id}",
        access_token=settings.databricks_token,
    )


def _qualified_table(table: str) -> str:
    """Return fully qualified table name: catalog.schema.table."""
    settings = get_settings()
    return f"{settings.databricks_catalog}.{settings.databricks_schema}.{table}"


def clear_table(table: str) -> None:
    """Truncate a Databricks table."""
    fqn = _qualified_table(table)
    with _get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(f"TRUNCATE TABLE {fqn}")
    logger.info("Cleared Databricks table %s", fqn)


def execute_many(table: str, columns: list[str], rows: list[tuple[Any, ...]]) -> int:
    """Insert rows into a Databricks Delta table using inline SQL values."""
    if not rows:
        return 0

    fqn = _qualified_table(table)
    col_list = ", ".join(columns)

    inserted = 0
    batch_size = 50

    with _get_connection() as conn:
        with conn.cursor() as cursor:
            for i in range(0, len(rows), batch_size):
                batch = rows[i : i + batch_size]
                values_clauses = []
                for row in batch:
                    vals = ", ".join(_sql_literal(v) for v in row)
                    values_clauses.append(f"({vals})")

                sql = f"INSERT INTO {fqn} ({col_list}) VALUES {', '.join(values_clauses)}"
                cursor.execute(sql)
                inserted += len(batch)

    logger.info("Inserted %d rows into %s", inserted, fqn)
    return inserted


def merge_rows(
    table: str,
    columns: list[str],
    rows: list[tuple[Any, ...]],
    key_columns: list[str],
) -> int:
    """Upsert rows into a Databricks Delta table using MERGE INTO."""
    if not rows:
        return 0

    fqn = _qualified_table(table)
    non_key_cols = [c for c in columns if c not in key_columns]

    merge_condition = " AND ".join([f"target.{k} = source.{k}" for k in key_columns])
    update_set = ", ".join([f"target.{c} = source.{c}" for c in non_key_cols])
    insert_cols = ", ".join(columns)
    insert_vals = ", ".join([f"source.{c}" for c in columns])

    merged = 0
    batch_size = 50

    with _get_connection() as conn:
        with conn.cursor() as cursor:
            for i in range(0, len(rows), batch_size):
                batch = rows[i : i + batch_size]
                source_rows = []
                for row in batch:
                    vals = ", ".join(_sql_literal(v) for v in row)
                    source_rows.append(f"({vals})")

                values_table = f"(VALUES {', '.join(source_rows)}) AS source({', '.join(columns)})"

                sql = f"""
                MERGE INTO {fqn} AS target
                USING {values_table}
                ON {merge_condition}
                WHEN MATCHED THEN UPDATE SET {update_set}
                WHEN NOT MATCHED THEN INSERT ({insert_cols}) VALUES ({insert_vals})
                """
                cursor.execute(sql)
                merged += len(batch)

    logger.info("Merged %d rows into %s", merged, fqn)
    return merged


def is_available() -> bool:
    """Check if Databricks connection is configured and reachable."""
    settings = get_settings()
    if not all([settings.databricks_host, settings.databricks_token, settings.databricks_warehouse_id]):
        return False
    try:
        with _get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
        return True
    except Exception as exc:
        logger.warning("Databricks connection check failed: %s", exc)
        return False
