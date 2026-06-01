from datetime import datetime
from database.connection import get_database

async def create_snapshot(asset_id: str, state_dict: dict):
    db = get_database()
    today = datetime.utcnow().strftime("%Y-%m-%d")
    await db.snapshots_collection.insert_one({
        "asset_id": str(asset_id),
        "snapshot_date": today,
        "state": state_dict
    })

async def create_snapshots_bulk(assets: list):
    db = get_database()
    today = datetime.utcnow().strftime("%Y-%m-%d")
    docs = []
    for asset in assets:
        docs.append({
            "asset_id": str(asset["_id"]),
            "snapshot_date": today,
            "state": asset
        })
    if docs:
        await db.snapshots_collection.insert_many(docs)
