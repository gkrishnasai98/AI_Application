"""Simple API key authentication."""

from dataclasses import dataclass
from typing import Optional

from fastapi import Header, HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorDatabase

from config import get_settings


@dataclass
class AuthUser:
    user_id: str
    name: str
    email: str
    role: str
    api_key: str


async def seed_default_users(db: AsyncIOMotorDatabase) -> None:
    settings = get_settings()
    users = db["users"]

    defaults = [
        {
            "_id": "user-demo",
            "name": "Demo User",
            "email": "demo@local.dev",
            "role": "user",
            "api_key": settings.default_api_key,
        },
        {
            "_id": "user-admin",
            "name": "Admin User",
            "email": "admin@local.dev",
            "role": "admin",
            "api_key": settings.admin_api_key,
        },
    ]

    for user in defaults:
        existing = await users.find_one({"api_key": user["api_key"]})
        if not existing:
            await users.insert_one(user)


async def get_user_by_api_key(
    db: AsyncIOMotorDatabase, api_key: str
) -> Optional[AuthUser]:
    doc = await db["users"].find_one({"api_key": api_key})
    if not doc:
        return None
    return AuthUser(
        user_id=str(doc["_id"]),
        name=doc.get("name", "Unknown"),
        email=doc.get("email", ""),
        role=doc.get("role", "user"),
        api_key=api_key,
    )


async def require_auth(
    request: Request,
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
) -> AuthUser:
    db: AsyncIOMotorDatabase = request.app.state.db
    api_key = x_api_key or request.query_params.get("api_key")

    if not api_key:
        raise HTTPException(status_code=401, detail="Missing X-API-Key header")

    user = await get_user_by_api_key(db, api_key)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid API key")

    request.state.user = user
    return user


async def require_admin(user: AuthUser = None) -> AuthUser:
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
