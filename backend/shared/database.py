import os
from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URL = os.getenv("MONGO_URL", "mongodb://mongodb:27017")

_client = None
_db = None


def get_client() -> AsyncIOMotorClient:
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(MONGO_URL)
    return _client


def get_database(db_name: str):
    global _db
    client = get_client()
    _db = client[db_name]
    return _db


async def close_connection():
    global _client
    if _client:
        _client.close()
        _client = None
