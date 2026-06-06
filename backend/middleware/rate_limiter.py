"""Per-user daily token budget enforcement."""

from __future__ import annotations

from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorDatabase

from config import get_settings


async def get_usage_today(db: AsyncIOMotorDatabase, user_id: str) -> int:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    doc = await db["usage_stats"].find_one({"user_id": user_id, "date": today})
    return int(doc.get("total_tokens", 0)) if doc else 0


async def check_budget(db: AsyncIOMotorDatabase, user_id: str) -> dict:
    settings = get_settings()
    used = await get_usage_today(db, user_id)
    budget = settings.daily_token_budget
    remaining = max(budget - used, 0)
    return {
        "user_id": user_id,
        "daily_budget": budget,
        "used_today": used,
        "remaining": remaining,
        "allowed": used < budget,
    }


async def record_usage(
    db: AsyncIOMotorDatabase,
    user_id: str,
    tokens: int,
    model: str = "",
) -> None:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    await db["usage_stats"].update_one(
        {"user_id": user_id, "date": today},
        {
            "$inc": {"total_tokens": tokens, "requests": 1},
            "$set": {"last_model": model, "updated_at": datetime.now(timezone.utc)},
        },
        upsert=True,
    )


async def set_user_budget(db: AsyncIOMotorDatabase, user_id: str, budget: int) -> None:
    await db["user_budgets"].update_one(
        {"user_id": user_id},
        {"$set": {"daily_budget": budget, "updated_at": datetime.now(timezone.utc)}},
        upsert=True,
    )


async def get_user_budget(db: AsyncIOMotorDatabase, user_id: str) -> int:
    doc = await db["user_budgets"].find_one({"user_id": user_id})
    if doc and doc.get("daily_budget"):
        return int(doc["daily_budget"])
    return get_settings().daily_token_budget
