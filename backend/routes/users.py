"""User identity endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from agents.insights.skills.identity_resolver import get_360_view, resolve_identity, upsert_unified_user
from auth import AuthUser, require_auth
from db.query_engine import get_query_engine

router = APIRouter(prefix="/api/users", tags=["users"])


class UserMappingRequest(BaseModel):
    canonical_id: str
    github_login: str = ""
    github_email: str = ""
    openai_user: str = ""
    cursor_user: str = ""
    full_name: str = ""


@router.get("/")
async def list_users(user: AuthUser = Depends(require_auth)):
    engine = get_query_engine()
    return engine.execute("SELECT * FROM unified_users ORDER BY full_name")


@router.get("/search")
async def search_users(q: str, user: AuthUser = Depends(require_auth)):
    return resolve_identity(q)


@router.get("/{canonical_id}/360")
async def user_360(canonical_id: str, user: AuthUser = Depends(require_auth)):
    result = get_360_view(canonical_id)
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return result[0]


@router.post("/mapping")
async def create_or_update_mapping(
    body: UserMappingRequest,
    user: AuthUser = Depends(require_auth),
):
    upsert_unified_user(
        canonical_id=body.canonical_id,
        github_login=body.github_login,
        github_email=body.github_email,
        openai_user=body.openai_user,
        cursor_user=body.cursor_user,
        full_name=body.full_name,
    )
    return {"status": "ok", "canonical_id": body.canonical_id}
