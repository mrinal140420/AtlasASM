import asyncio
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database.connection import connect_db, close_db, get_database
from backend.database.indexes import ensure_indexes
from risk_engine.scorer import score_asset
from datetime import datetime

async def main():
    await connect_db()
    await ensure_indexes()
    db = get_database()
    
    target = "scanme.nmap.org"
    print(f"Seeding demo data for {target}")
    
    asset = {
        "target": target,
        "subdomain": target,
        "ip_addresses": ["45.33.32.156"],
        "status": "alive",
        "http_status_code": 200,
        "title": "Go ahead and ScanMe!",
        "tech_stack": ["Apache", "Ubuntu"],
        "open_ports": [22, 80, 9929, 31337],
        "services": {"22": "ssh", "80": "http", "9929": "nping-echo", "31337": "Elite"},
        "first_seen": datetime.utcnow(),
        "last_seen": datetime.utcnow(),
        "tags": ["demo"]
    }
    
    score, factors = score_asset(asset)
    asset["risk_score"] = score
    asset["risk_factors"] = factors
    
    res = await db.assets_collection.insert_one(asset)
    print(f"Inserted demo asset {res.inserted_id} with score {score}")
    
    await db.scans_collection.insert_one({
        "target": target,
        "status": "completed",
        "modules": ["discovery", "fingerprint", "ports"],
        "assets_found": 1,
        "started_at": datetime.utcnow(),
        "completed_at": datetime.utcnow()
    })
    
    await close_db()
    print("Done")

if __name__ == "__main__":
    asyncio.run(main())
