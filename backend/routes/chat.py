"""SSE chat streaming endpoint."""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from auth import AuthUser, require_auth
from middleware.rate_limiter import check_budget, record_usage
from middleware.sanitization import sanitize_question
from orchestrator import get_orchestrator

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    thread_id: str | None = None


@router.post("/stream")
async def chat_stream(
    body: ChatRequest,
    request: Request,
    user: AuthUser = Depends(require_auth),
):
    db = request.app.state.db
    budget = await check_budget(db, user.user_id)
    if not budget["allowed"]:
        raise HTTPException(
            status_code=429,
            detail=f"Daily token budget exceeded. Remaining: {budget['remaining']}",
        )

    thread_id = body.thread_id or str(uuid.uuid4())
    orchestrator = get_orchestrator(db=db)
    question = sanitize_question(body.message)

    async def event_generator():
        total_chars = 0
        try:
            async for event in orchestrator.stream_chat(question, thread_id, user.user_id):
                if event.get("type") == "content":
                    total_chars += len(event.get("delta", ""))
                yield {"event": "message", "data": json.dumps(event)}
            # Rough token estimate for budget tracking
            await record_usage(db, user.user_id, max(total_chars // 4, 1))
            yield {"event": "message", "data": json.dumps({"type": "done", "thread_id": thread_id})}
        except Exception as exc:
            yield {"event": "message", "data": json.dumps({"type": "error", "message": str(exc)})}

    return EventSourceResponse(
        event_generator(),
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
