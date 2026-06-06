"""Data ingestion trigger endpoints."""

from fastapi import APIRouter, Depends

from auth import AuthUser, require_auth
from ingestion.claude_collector import collect_claude_usage
from ingestion.cursor_collector import collect_cursor_sessions
from ingestion.github_bootstrap import bootstrap_github_repo
from ingestion.github_collector import collect_github_data
from ingestion.governance_seed import seed_governance_data
from ingestion.langfuse_collector import collect_langfuse_traces
from ingestion.openai_collector import collect_openai_usage
from ingestion.run_all import run_all_ingestion
from ingestion.seed_data import seed_all_tables

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


@router.post("/all")
async def ingest_all(user: AuthUser = Depends(require_auth)):
    return await run_all_ingestion()


@router.post("/openai")
async def ingest_openai(user: AuthUser = Depends(require_auth)):
    return await collect_openai_usage()


@router.post("/github")
async def ingest_github(user: AuthUser = Depends(require_auth)):
    return await collect_github_data()


@router.post("/cursor")
async def ingest_cursor(user: AuthUser = Depends(require_auth)):
    return collect_cursor_sessions()


@router.post("/langfuse")
async def ingest_langfuse(user: AuthUser = Depends(require_auth)):
    return await collect_langfuse_traces()


@router.post("/seed")
async def ingest_seed(force: bool = True, user: AuthUser = Depends(require_auth)):
    return seed_all_tables(force=force)


@router.post("/materialize")
async def ingest_materialize(user: AuthUser = Depends(require_auth)):
    from ingestion.materialize import refresh_all_aggregates
    return refresh_all_aggregates()


@router.post("/claude")
async def ingest_claude(user: AuthUser = Depends(require_auth)):
    return await collect_claude_usage()


@router.post("/governance/seed")
async def ingest_governance_seed(force: bool = True, user: AuthUser = Depends(require_auth)):
    return seed_governance_data(force=force)


@router.post("/github/bootstrap")
async def ingest_github_bootstrap(user: AuthUser = Depends(require_auth)):
    return await bootstrap_github_repo()
