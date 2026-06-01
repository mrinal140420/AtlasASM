import json
import asyncio
import os
from bson import json_util
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database.connection import connect_db, close_db, get_database

async def main():
    await connect_db()
    db = get_database()
    
    out_dir = os.path.join(os.path.dirname(__file__), 'data')
    os.makedirs(out_dir, exist_ok=True)
    
    collections = ['assets', 'scans', 'alerts', 'snapshots', 'relationships']
    for coll in collections:
        cursor = db[coll].find({})
        docs = await cursor.to_list(length=None)
        with open(os.path.join(out_dir, f"{coll}.json"), 'w') as f:
            json.dump(docs, f, default=json_util.default, indent=2)
            
        print(f"Exported {len(docs)} documents from {coll}")
        
    await close_db()

if __name__ == "__main__":
    asyncio.run(main())
