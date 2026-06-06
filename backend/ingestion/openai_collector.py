"""OpenAI Usage API collector."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from config import get_settings
from db.query_engine import get_query_engine

MODEL_PRICING = {
    "gpt-4o": {"input": 0.0025, "output": 0.01},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "gpt-4-turbo": {"input": 0.01, "output": 0.03},
    "gpt-4": {"input": 0.03, "output": 0.06},
    "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
    "o1": {"input": 0.015, "output": 0.06},
    "o1-mini": {"input": 0.003, "output": 0.012},
    "o3-mini": {"input": 0.0011, "output": 0.0044},
}


def _estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Estimate cost from token counts using known pricing (per 1K tokens)."""
    pricing = MODEL_PRICING.get(model or "")
    if not pricing:
        for key, val in MODEL_PRICING.items():
            if key in (model or "").lower():
                pricing = val
                break
    if not pricing:
        pricing = {"input": 0.002, "output": 0.008}
    return (input_tokens / 1000 * pricing["input"]) + (output_tokens / 1000 * pricing["output"])


async def _resolve_org_members(client: httpx.AsyncClient, headers: dict) -> dict[str, str]:
    """Fetch org members and return a map of user_id -> email."""
    try:
        resp = await client.get("https://api.openai.com/v1/organization/users", headers=headers)
        if resp.status_code != 200:
            return {}
        data = resp.json()
        members = data.get("members", data.get("data", []))
        return {m["id"]: m.get("email") or m.get("name", m["id"]) for m in members if "id" in m}
    except Exception:
        return {}


def _valid_org_id(org_id: str) -> bool:
    org_id = (org_id or "").strip()
    return org_id.startswith("org-") and not org_id.startswith("ghp_")


async def _ingest_from_langfuse_fallback(engine, days: int = 30) -> list[tuple[Any, ...]]:
    """Use agent traces as OpenAI usage proxy when org usage API is unavailable."""
    since = (datetime.now(timezone.utc) - timedelta(days=days)).date()
    try:
        rows_raw = engine.execute(
            f"""
            SELECT DATE(timestamp) AS usage_date, model,
                   COUNT(*) AS requests,
                   SUM(prompt_tokens) AS prompt_tokens,
                   SUM(completion_tokens) AS completion_tokens,
                   SUM(total_tokens) AS total_tokens,
                   SUM(cost_usd) AS cost_usd,
                   user_id
            FROM langfuse_traces
            WHERE timestamp >= '{since.isoformat()}'
            GROUP BY DATE(timestamp), model, user_id
            """
        )
    except Exception:
        return []

    return [
        (
            r["usage_date"],
            r.get("model") or "unknown",
            int(r.get("requests") or 0),
            int(r.get("prompt_tokens") or 0),
            int(r.get("completion_tokens") or 0),
            int(r.get("total_tokens") or 0),
            float(r.get("cost_usd") or 0),
            r.get("user_id") or "agent",
        )
        for r in rows_raw
    ]


async def collect_openai_usage(days: int = 30) -> dict[str, Any]:
    settings = get_settings()

    # Prefer OPENAI_ADMIN_KEY for usage APIs (has org billing scope)
    # Falls back to OPENAI_API_KEY if admin key not set
    admin_key = (settings.openai_admin_key or "").strip()
    api_key = admin_key if admin_key and admin_key != "sk-..." else (settings.openai_api_key or "").strip()

    if not api_key or api_key == "sk-...":
        return {"status": "skipped", "reason": "No API key configured for usage ingestion", "rows": 0}

    engine = get_query_engine()
    engine.clear_table("openai_usage")

    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)
    start_ts = int(start.timestamp())
    end_ts = int(end.timestamp())

    headers = {"Authorization": f"Bearer {api_key}"}
    org_id = (settings.openai_org_id or "").strip()
    if org_id and not _valid_org_id(org_id):
        return {
            "status": "error",
            "reason": (
                "OPENAI_ORG_ID is invalid (must start with 'org-', not a GitHub token). "
                "Set it from https://platform.openai.com/settings/organization "
                "or leave empty and use Langfuse/agent traces as usage proxy."
            ),
            "rows": 0,
        }
    if org_id:
        headers["OpenAI-Organization"] = org_id

    params: dict[str, Any] = {"start_time": start_ts, "end_time": end_ts, "bucket_width": "1d", "group_by": ["model", "user_id"]}
    rows: list[tuple[Any, ...]] = []

    async with httpx.AsyncClient(timeout=60.0) as client:
        url = "https://api.openai.com/v1/organization/usage/completions"

        # Resolve org members to map user_id -> email/name
        user_map = await _resolve_org_members(client, headers)

        # First request to check access
        try:
            response = await client.get(url, headers=headers, params=params)
        except httpx.HTTPError as exc:
            response = None
            api_error = str(exc)

        # If access denied, fall back
        if response is not None and response.status_code in (401, 403):
            fallback = await _ingest_from_langfuse_fallback(engine, days)
            if fallback:
                engine.execute_many(
                    """INSERT INTO openai_usage
                    (usage_date, model, requests, prompt_tokens, completion_tokens, total_tokens, cost_usd, openai_user)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    fallback,
                )
                return {
                    "status": "partial",
                    "source": "langfuse_fallback",
                    "reason": f"OpenAI org API returned {response.status_code}. Loaded from langfuse_traces.",
                    "rows": len(fallback),
                }
            return {
                "status": "error",
                "reason": (
                    f"OpenAI org usage API returned {response.status_code}. "
                    "Set OPENAI_ADMIN_KEY to an admin-level key with org reader scope."
                ),
                "rows": 0,
            }

        if response is None:
            return {"status": "error", "reason": api_error, "rows": 0}

        if response.status_code == 404:
            return {"status": "partial", "reason": "Organization usage API not available", "rows": 0}

        try:
            response.raise_for_status()
        except httpx.HTTPError as exc:
            return {"status": "error", "reason": str(exc), "rows": 0}

        # Paginate through all results
        page_token = None
        pages_fetched = 0
        while pages_fetched < 20:
            if pages_fetched == 0:
                payload = response.json()
            else:
                p = dict(params)
                if page_token:
                    p["page"] = page_token
                resp = await client.get(url, headers=headers, params=p)
                if resp.status_code != 200:
                    break
                payload = resp.json()

            for bucket in payload.get("data", []):
                if not isinstance(bucket, dict):
                    continue
                bucket_start = bucket.get("start_time")
                if isinstance(bucket_start, (int, float)):
                    usage_date = datetime.fromtimestamp(bucket_start, tz=timezone.utc).date()
                else:
                    usage_date = datetime.now(timezone.utc).date()

                for result in bucket.get("results", []):
                    if not isinstance(result, dict):
                        continue
                    model = result.get("model") or "unknown"
                    requests_count = int(result.get("num_model_requests", 0) or 0)
                    input_tokens = int(result.get("input_tokens", 0) or 0)
                    output_tokens = int(result.get("output_tokens", 0) or 0)
                    total = input_tokens + output_tokens
                    cost = float(result.get("cost_usd", 0) or 0)
                    if cost == 0 and total > 0:
                        cost = round(_estimate_cost(model, input_tokens, output_tokens), 6)
                    raw_user_id = result.get("user_id") or ""
                    openai_user = user_map.get(raw_user_id, raw_user_id) or "default"
                    rows.append((usage_date, model, requests_count, input_tokens, output_tokens, total, cost, openai_user))

            pages_fetched += 1
            if not payload.get("has_more"):
                break
            page_token = payload.get("next_page")
            if not page_token:
                break

    if rows:
        engine.execute_many(
            """INSERT INTO openai_usage
            (usage_date, model, requests, prompt_tokens, completion_tokens, total_tokens, cost_usd, openai_user)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )
        return {"status": "ok", "source": "completions_api", "rows": len(rows), "pages": pages_fetched}

    return {"status": "partial", "reason": "OpenAI usage API returned no rows for this period", "rows": 0}
