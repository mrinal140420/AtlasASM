"""
MongoDB async connection management using Motor.

Provides a singleton client and convenient collection accessors.
Use connect_db() / close_db() in the FastAPI lifespan context.
"""

import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from config import settings

logger = logging.getLogger(__name__)

# Module-level singleton references
_client: Optional[AsyncIOMotorClient] = None
_database: Optional[AsyncIOMotorDatabase] = None


async def connect_db() -> None:
    """Initialize the Motor client and verify connectivity.

    Called once during application startup via the FastAPI lifespan.
    """
    global _client, _database
    logger.info("Connecting to MongoDB at %s ...", settings.MONGODB_URL)
    _client = AsyncIOMotorClient(settings.MONGODB_URL)
    _database = _client[settings.MONGODB_DB]

    # Verify connectivity with a ping
    try:
        await _client.admin.command("ping")
        logger.info("MongoDB connection established — database: %s", settings.MONGODB_DB)
    except Exception as exc:
        logger.warning("MongoDB ping failed (continuing startup): %s", exc)


async def close_db() -> None:
    """Close the Motor client connection.

    Called once during application shutdown via the FastAPI lifespan.
    """
    global _client, _database
    if _client is not None:
        logger.info("Closing MongoDB connection ...")
        _client.close()
        _client = None
        _database = None
        logger.info("MongoDB connection closed.")


def get_database() -> AsyncIOMotorDatabase:
    """Return the current database handle.

    Raises:
        RuntimeError: If called before connect_db().
    """
    if _database is None:
        raise RuntimeError(
            "Database not initialized. Call connect_db() first "
            "(this happens automatically during app startup)."
        )
    return _database


# ---------------------------------------------------------------------------
# Collection accessors — thin helpers to avoid repeating collection names.
# ---------------------------------------------------------------------------

def assets_collection():
    """Return the 'assets' collection."""
    return get_database()["assets"]


def scans_collection():
    """Return the 'scans' collection."""
    return get_database()["scans"]


def alerts_collection():
    """Return the 'alerts' collection."""
    return get_database()["alerts"]


def relationships_collection():
    """Return the 'relationships' collection."""
    return get_database()["relationships"]


def snapshots_collection():
    """Return the 'snapshots' collection."""
    return get_database()["snapshots"]
