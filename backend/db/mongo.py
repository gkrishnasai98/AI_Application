"""MongoDB connection and helpers."""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from config import get_settings


def create_mongo_client() -> AsyncIOMotorClient:
    settings = get_settings()
    return AsyncIOMotorClient(settings.mongodb_uri)


def get_database(client: AsyncIOMotorClient) -> AsyncIOMotorDatabase:
    settings = get_settings()
    db_name = settings.mongodb_uri.rsplit("/", 1)[-1].split("?")[0]
    return client[db_name]
