"""Databricks Genie Conversation API client.

Provides async natural language querying via a Genie Space.
The agent sends a question, Genie generates SQL, executes it, and returns results.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

from config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class GenieResult:
    success: bool
    question: str
    sql: str = ""
    description: str = ""
    columns: list[str] = field(default_factory=list)
    rows: list[dict[str, Any]] = field(default_factory=list)
    error: str = ""

    def to_formatted_string(self) -> str:
        if not self.success:
            return f"Genie error: {self.error}"
        if not self.rows:
            return f"Genie returned no results. SQL: {self.sql}"
        header = " | ".join(self.columns)
        lines = [header, "-" * len(header)]
        for row in self.rows[:50]:
            lines.append(" | ".join(str(row.get(c, "")) for c in self.columns))
        result = "\n".join(lines)
        if self.sql:
            result += f"\n\n[Generated SQL: {self.sql}]"
        return result


def is_genie_available() -> bool:
    settings = get_settings()
    return bool(
        settings.genie_enabled
        and settings.databricks_genie_space_id
        and settings.databricks_host
        and settings.databricks_token
    )


def _get_base_url() -> str:
    settings = get_settings()
    host = settings.databricks_host.rstrip("/")
    if not host.startswith("http"):
        host = f"https://{host}"
    return host


def _get_headers() -> dict[str, str]:
    settings = get_settings()
    return {
        "Authorization": f"Bearer {settings.databricks_token}",
        "Content-Type": "application/json",
    }


async def ask_genie(question: str, conversation_id: str | None = None) -> GenieResult:
    """Send a question to Genie and poll until response is ready."""
    settings = get_settings()

    if not is_genie_available():
        return GenieResult(
            success=False,
            question=question,
            error="Genie not configured (missing space_id or credentials)",
        )

    base_url = _get_base_url()
    space_id = settings.databricks_genie_space_id
    headers = _get_headers()
    timeout = settings.genie_timeout_seconds

    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            if conversation_id:
                url = f"{base_url}/api/2.0/genie/spaces/{space_id}/conversations/{conversation_id}/messages"
            else:
                url = f"{base_url}/api/2.0/genie/spaces/{space_id}/start-conversation"

            resp = await client.post(url, json={"content": question}, headers=headers)

            if resp.status_code not in (200, 201):
                return GenieResult(
                    success=False,
                    question=question,
                    error=f"Genie API returned {resp.status_code}: {resp.text[:200]}",
                )

            data = resp.json()
            conv_id = data.get("conversation_id", conversation_id)
            message_id = data.get("message_id")

            if not message_id and "messages" in data:
                msgs = data["messages"]
                if msgs:
                    message_id = msgs[-1].get("id")

            if not message_id:
                return GenieResult(
                    success=False,
                    question=question,
                    error="No message_id in Genie response",
                )

            result = await _poll_message(client, base_url, space_id, conv_id, message_id, headers, timeout)
            result.question = question
            return result

        except httpx.TimeoutException:
            return GenieResult(success=False, question=question, error="Genie request timed out")
        except Exception as exc:
            logger.warning("Genie API error: %s", exc)
            return GenieResult(success=False, question=question, error=str(exc)[:200])


async def _poll_message(
    client: httpx.AsyncClient,
    base_url: str,
    space_id: str,
    conversation_id: str,
    message_id: str,
    headers: dict[str, str],
    timeout: int,
) -> GenieResult:
    """Poll the message endpoint until status is COMPLETED or timeout."""
    url = f"{base_url}/api/2.0/genie/spaces/{space_id}/conversations/{conversation_id}/messages/{message_id}"
    elapsed = 0.0
    poll_interval = 1.5

    while elapsed < timeout:
        resp = await client.get(url, headers=headers)
        if resp.status_code != 200:
            return GenieResult(success=False, question="", error=f"Poll returned {resp.status_code}")

        data = resp.json()
        status = data.get("status", "")

        if status == "COMPLETED":
            return await _extract_result(data, base_url, space_id, conversation_id, message_id, headers, client)

        if status in ("FAILED", "CANCELLED"):
            error_msg = data.get("error", {}).get("message", status)
            return GenieResult(success=False, question="", error=f"Genie {status}: {error_msg}")

        await asyncio.sleep(poll_interval)
        elapsed += poll_interval

    return GenieResult(success=False, question="", error="Genie polling timed out")


async def _extract_result(
    data: dict,
    base_url: str,
    space_id: str,
    conversation_id: str,
    message_id: str,
    headers: dict[str, str],
    client: httpx.AsyncClient,
) -> GenieResult:
    """Extract SQL and query results from a completed Genie message."""
    sql = ""
    description = ""

    logger.info("Genie raw response keys: %s", list(data.keys()))

    attachments = data.get("attachments", [])
    query_attachment = None

    for att in attachments:
        att_type = att.get("type", "")
        logger.info("Genie attachment type=%s keys=%s", att_type, list(att.keys()))
        if att_type in ("QUERY", "query"):
            query_attachment = att
            query_obj = att.get("query", att.get("sql", {}))
            if isinstance(query_obj, dict):
                sql = query_obj.get("query", query_obj.get("statement", ""))
                description = query_obj.get("description", "")
            elif isinstance(query_obj, str):
                sql = query_obj
            break
        elif att_type in ("TEXT", "text"):
            text_obj = att.get("text", att)
            if isinstance(text_obj, dict):
                description = text_obj.get("content", text_obj.get("body", ""))
            elif isinstance(text_obj, str):
                description = text_obj

    if not attachments:
        content = data.get("content", "")
        if content:
            description = content
        snippets = data.get("snippets", [])
        for s in snippets:
            if s.get("type") in ("QUERY", "query"):
                query_attachment = s
                sql = s.get("query", s.get("sql", ""))
                break

    if not query_attachment:
        return GenieResult(
            success=True,
            question="",
            sql=sql,
            description=description or data.get("content", ""),
        )

    attachment_id = query_attachment.get("id", "")
    if attachment_id:
        result_url = (
            f"{base_url}/api/2.0/genie/spaces/{space_id}"
            f"/conversations/{conversation_id}/messages/{message_id}"
            f"/attachments/{attachment_id}/query-result"
        )
        logger.info("Fetching Genie query result from: %s", result_url)
        try:
            result_resp = await client.get(result_url, headers=headers)
            logger.info("Genie query-result status=%d", result_resp.status_code)
            if result_resp.status_code == 200:
                result_data = result_resp.json()
                logger.info("Genie query-result keys: %s", list(result_data.keys()))
                schema = result_data.get("manifest", result_data.get("schema", {}))
                if isinstance(schema, dict):
                    col_list = schema.get("schema", schema).get("columns", schema.get("columns", []))
                else:
                    col_list = []
                columns = [col.get("name", col.get("column_name", "")) for col in col_list]
                rows_raw = result_data.get("data_array", result_data.get("result", {}).get("data_array", []))
                rows = [dict(zip(columns, row)) for row in rows_raw]
                return GenieResult(
                    success=True,
                    question="",
                    sql=sql,
                    description=description,
                    columns=columns,
                    rows=rows,
                )
            else:
                logger.warning("Genie query-result error: %s", result_resp.text[:300])
        except Exception as exc:
            logger.warning("Failed to fetch Genie query result: %s", exc)

    return GenieResult(
        success=True,
        question="",
        sql=sql,
        description=description,
    )
