import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import sys

async def fix():
    try:
        client = AsyncIOMotorClient("mongodb://atlasasm-mongo:27017")
        db = client.atlasasm
        result = await db.scans.update_many(
            {"status": "running"}, 
            {"$set": {"status": "failed", "error": "Scan interrupted by system restart"}}
        )
        print(f"Fixed {result.modified_count} hanging scans.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        client.close()

asyncio.run(fix())
