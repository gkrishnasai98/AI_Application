"""FastAPI application entry point."""

from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from auth import seed_default_users
from config import get_settings
from db.mongo import create_mongo_client, get_database
from db.schema import init_database
from routes.admin import router as admin_router
from routes.chat import router as chat_router
from routes.governance import router as governance_router
from routes.ingest import router as ingest_router
from routes.metrics import router as metrics_router
from routes.users import router as users_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    client = create_mongo_client()
    db = get_database(client)
    app.state.mongo_client = client
    app.state.db = db

    await seed_default_users(db)
    init_database()

    print("\n=== AI Demo App Backend ===")
    print(f"API: http://{settings.host}:{settings.port}")
    print(f"Default API key: {settings.default_api_key}")
    print(f"Admin API key: {settings.admin_api_key}")
    print("Run POST /api/ingest/all to pull real data from configured sources\n")

    yield

    client.close()


app = FastAPI(title="AI Demo App", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(metrics_router)
app.include_router(users_router)
app.include_router(admin_router)
app.include_router(ingest_router)
app.include_router(governance_router)


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run("main:app", host=settings.host, port=settings.port, reload=True)
