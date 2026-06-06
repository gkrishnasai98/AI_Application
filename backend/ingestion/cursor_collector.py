"""Read Cursor local telemetry if available."""

from __future__ import annotations

import json
import sqlite3
from datetime import date
from pathlib import Path
from typing import Any, Iterator

from db.query_engine import get_query_engine


def _cursor_paths() -> list[Path]:
    home = Path.home()
    return [
        home / ".cursor",
        home / "Library" / "Application Support" / "Cursor",
        home / ".config" / "Cursor",
    ]


def _find_sqlite_files() -> list[Path]:
    files: list[Path] = []
    for base in _cursor_paths():
        if not base.exists():
            continue
        for path in base.rglob("*.vscdb"):
            files.append(path)
        for path in base.rglob("*.sqlite"):
            files.append(path)
    return files[:5]


def _iter_dict_records(data: Any) -> Iterator[dict[str, Any]]:
    """Normalize parsed JSON into dict records (handles list or nested structures)."""
    if isinstance(data, dict):
        yield data
        for value in data.values():
            yield from _iter_dict_records(value)
    elif isinstance(data, list):
        for item in data:
            yield from _iter_dict_records(item)


def _extract_session_from_record(data: dict[str, Any]) -> tuple[str, int] | None:
    text_blob = json.dumps(data).lower()
    if "model" not in text_blob and "token" not in text_blob:
        return None

    model = (
        data.get("model")
        or data.get("modelName")
        or data.get("model_name")
        or "unknown"
    )
    tokens_raw = (
        data.get("tokens")
        or data.get("tokenCount")
        or data.get("token_count")
        or data.get("total_tokens")
        or 0
    )
    try:
        tokens = int(tokens_raw)
    except (TypeError, ValueError):
        tokens = 0

    if model == "unknown" and tokens == 0:
        return None
    return str(model), tokens


def collect_cursor_sessions() -> dict[str, Any]:
    engine = get_query_engine()
    engine.clear_table("cursor_sessions")

    rows: list[tuple[Any, ...]] = []
    session_idx = 0
    files_scanned = 0

    for db_file in _find_sqlite_files():
        files_scanned += 1
        try:
            conn = sqlite3.connect(f"file:{db_file}?mode=ro", uri=True)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [r[0] for r in cursor.fetchall()]
            for table in tables:
                try:
                    cursor.execute(f"SELECT key, value FROM {table} LIMIT 500")
                    for _key, value in cursor.fetchall():
                        if not isinstance(value, (str, bytes)):
                            continue
                        text = value.decode() if isinstance(value, bytes) else value
                        if "model" not in text.lower() and "token" not in text.lower():
                            continue
                        try:
                            parsed = json.loads(text)
                        except json.JSONDecodeError:
                            continue

                        for record in _iter_dict_records(parsed):
                            extracted = _extract_session_from_record(record)
                            if not extracted:
                                continue
                            model, tokens = extracted
                            session_idx += 1
                            rows.append(
                                (
                                    f"cursor-{session_idx}",
                                    date.today(),
                                    model,
                                    tokens,
                                    30,
                                    "chat",
                                    "local-user",
                                )
                            )
                except sqlite3.Error:
                    continue
            conn.close()
        except sqlite3.Error:
            continue

    if rows:
        engine.execute_many(
            """
            INSERT INTO cursor_sessions
            (session_id, session_date, model_used, tokens_estimated, duration_mins, session_type, cursor_user)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

    return {
        "status": "ok",
        "rows": len(rows),
        "files_scanned": files_scanned,
        "note": "Cursor telemetry format varies; 0 rows is normal if local DB layout differs",
    }
