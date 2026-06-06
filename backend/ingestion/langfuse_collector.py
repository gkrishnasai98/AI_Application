"""Pull Langfuse traces into DuckDB."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from config import get_settings
from db.query_engine import get_query_engine

logger = logging.getLogger(__name__)

_RATE_DELAY = 0.5  # seconds between API calls to avoid 502s


async def _fetch_with_retry(
    client: httpx.AsyncClient, url: str, params: dict, retries: int = 2
) -> httpx.Response | None:
    for attempt in range(retries + 1):
        try:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                return resp
            if resp.status_code in (429, 502, 503) and attempt < retries:
                await asyncio.sleep(2 * (attempt + 1))
                continue
            return resp
        except (httpx.TimeoutException, httpx.ConnectError):
            if attempt < retries:
                await asyncio.sleep(2)
                continue
    return None


async def collect_langfuse_traces(days: int = 30) -> dict[str, Any]:
    settings = get_settings()
    if not settings.langfuse_enabled:
        return {"status": "skipped", "reason": "Langfuse not configured", "rows": 0}

    engine = get_query_engine()
    engine.clear_table("langfuse_traces")

    auth = (settings.langfuse_public_key, settings.langfuse_secret_key)
    base = settings.langfuse_host.rstrip("/")
    from_time = datetime.now(timezone.utc) - timedelta(days=days)

    rows: list[tuple[Any, ...]] = []

    async with httpx.AsyncClient(timeout=30.0, auth=auth) as client:
        # Single pass: fetch generation observations for model names + token counts
        generation_models: dict[str, str] = {}
        obs_tokens: dict[str, dict[str, int]] = {}

        obs_page = 1
        while obs_page <= 5:
            resp = await _fetch_with_retry(
                client,
                f"{base}/api/public/observations",
                params={"type": "GENERATION", "limit": 100, "page": obs_page},
            )
            if resp is None or resp.status_code != 200:
                logger.warning("Observations fetch stopped at page %d", obs_page)
                break
            data = resp.json()
            obs_list = data.get("data", [])
            if not obs_list:
                break
            for obs in obs_list:
                tid = obs.get("traceId")
                if not tid:
                    continue
                m = obs.get("model")
                if m and tid not in generation_models:
                    generation_models[tid] = m
                obs_usage = obs.get("usage") or {}
                inp = obs_usage.get("input", obs_usage.get("promptTokens", 0)) or 0
                out = obs_usage.get("output", obs_usage.get("completionTokens", 0)) or 0
                tot = obs_usage.get("total", obs_usage.get("totalTokens", 0)) or 0
                if tid not in obs_tokens:
                    obs_tokens[tid] = {"input": 0, "output": 0, "total": 0}
                obs_tokens[tid]["input"] += inp
                obs_tokens[tid]["output"] += out
                obs_tokens[tid]["total"] += tot if tot else (inp + out)
            obs_page += 1
            await asyncio.sleep(_RATE_DELAY)

        # Fetch traces
        page = 1
        while page <= 5:
            await asyncio.sleep(_RATE_DELAY)
            resp = await _fetch_with_retry(
                client,
                f"{base}/api/public/traces",
                params={"page": page, "limit": 100},
            )
            if resp is None or resp.status_code != 200:
                logger.warning("Traces fetch stopped at page %d (status=%s)", page, resp.status_code if resp else "timeout")
                break
            payload = resp.json()
            traces = payload.get("data", payload if isinstance(payload, list) else [])
            if not traces:
                break

            for trace in traces:
                ts = trace.get("timestamp") or trace.get("createdAt")
                if ts:
                    try:
                        trace_dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                        if trace_dt < from_time:
                            continue
                    except ValueError:
                        pass

                trace_id = trace.get("id", "")

                # Token counts: prefer observation-level sums, fall back to trace-level
                usage = trace.get("usage") or {}
                trace_prompt = usage.get("input", usage.get("promptTokens", 0)) or 0
                trace_completion = usage.get("output", usage.get("completionTokens", 0)) or 0

                obs_data = obs_tokens.get(trace_id, {})
                prompt_tokens = obs_data.get("input", 0) or trace_prompt
                completion_tokens = obs_data.get("output", 0) or trace_completion
                total = obs_data.get("total", 0) or (prompt_tokens + completion_tokens)

                total_cost = float(trace.get("totalCost", 0) or 0)

                metadata = trace.get("metadata") or {}
                model = (
                    trace.get("model")
                    or metadata.get("model")
                    or generation_models.get(trace_id)
                    or settings.default_llm_model
                )

                latency_raw = trace.get("latency", 0) or 0
                latency_ms = int(float(latency_raw) * 1000) if float(latency_raw) < 1000 else int(latency_raw)

                rows.append(
                    (
                        trace_id,
                        ts,
                        trace.get("userId") or trace.get("user_id"),
                        model,
                        prompt_tokens,
                        completion_tokens,
                        total,
                        latency_ms,
                        total_cost,
                        len(trace.get("observations", []) or []),
                        (trace.get("input") or "")[:500] if isinstance(trace.get("input"), str) else "",
                    )
                )
            page += 1

    if rows:
        engine.execute_many(
            """
            INSERT INTO langfuse_traces
            (trace_id, timestamp, user_id, model, prompt_tokens, completion_tokens,
             total_tokens, latency_ms, cost_usd, tool_calls, prompt_text)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

    return {"status": "ok", "rows": len(rows)}
