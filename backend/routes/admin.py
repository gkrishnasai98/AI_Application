"""Admin endpoints for usage monitoring and budget configuration."""

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from auth import AuthUser, require_auth
from config import get_settings
from db.query_engine import get_query_engine
from middleware.rate_limiter import check_budget, get_usage_today, set_user_budget

router = APIRouter(prefix="/api/admin", tags=["admin"])


class BudgetRequest(BaseModel):
    user_id: str
    daily_budget: int


async def require_admin_user(
    request: Request,
    user: AuthUser = Depends(require_auth),
) -> AuthUser:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


@router.get("/usage")
async def get_usage(
    request: Request,
    user: AuthUser = Depends(require_admin_user),
):
    db = request.app.state.db
    settings = get_settings()
    used = await get_usage_today(db, user.user_id)
    engine = get_query_engine()
    langfuse_usage = engine.execute(
        """
        SELECT user_id, SUM(total_tokens) AS tokens, SUM(cost_usd) AS cost, COUNT(*) AS traces
        FROM langfuse_traces
        GROUP BY user_id
        """
    )
    return {
        "daily_budget": settings.daily_token_budget,
        "used_today": used,
        "remaining": max(settings.daily_token_budget - used, 0),
        "by_user": langfuse_usage,
    }


@router.get("/prompts")
async def get_prompts(
    user: AuthUser = Depends(require_admin_user),
):
    engine = get_query_engine()
    return engine.execute(
        """
        SELECT trace_id, timestamp, user_id, model, total_tokens, cost_usd, latency_ms,
               LEFT(prompt_text, 300) AS prompt_preview
        FROM langfuse_traces
        ORDER BY timestamp DESC
        LIMIT 100
        """
    )


@router.post("/budget")
async def update_budget(
    body: BudgetRequest,
    request: Request,
    user: AuthUser = Depends(require_admin_user),
):
    db = request.app.state.db
    await set_user_budget(db, body.user_id, body.daily_budget)
    return {"status": "ok", "user_id": body.user_id, "daily_budget": body.daily_budget}


@router.get("/budget/{user_id}")
async def get_budget_status(
    user_id: str,
    request: Request,
    user: AuthUser = Depends(require_auth),
):
    db = request.app.state.db
    return await check_budget(db, user_id)
