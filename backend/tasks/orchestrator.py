"""
Scan pipeline orchestrator.

Coordinates the full scan lifecycle: discovery → fingerprint → port scan →
risk scoring → snapshots → relationship detection → alert broadcasting.
"""

import logging
from collections import defaultdict
from datetime import datetime, timezone

from bson import ObjectId

from database.connection import (
    assets_collection,
    scans_collection,
    relationships_collection,
)
from tasks.discovery import run_discovery
from tasks.fingerprint import run_fingerprint
from tasks.ports import run_portscan
from tasks.risk_scorer import score_all_assets
from monitoring.snapshotter import create_snapshots_bulk
from websocket_manager import manager

logger = logging.getLogger(__name__)


async def _detect_relationships(target: str) -> int:
    """Detect and store relationships between assets for a target.

    Currently detects:
    - same_ip: assets sharing an IP address
    - parent_domain: subdomain → parent domain relationships

    Args:
        target: Root domain to detect relationships for.

    Returns:
        Number of relationships created.
    """
    assets = assets_collection()
    rels = relationships_collection()

    all_assets = await assets.find({"target": target}).to_list(length=10000)
    if not all_assets:
        return 0

    created = 0
    now = datetime.now(timezone.utc)

    # ── Same IP relationships ───────────────────────────────────────────
    ip_to_assets: dict[str, list[str]] = defaultdict(list)
    for asset in all_assets:
        asset_id = str(asset["_id"])
        for ip in asset.get("ip_addresses", []):
            ip_to_assets[ip].append(asset_id)

    for ip, asset_ids in ip_to_assets.items():
        if len(asset_ids) < 2:
            continue
        # Create pairwise relationships (avoid duplicates)
        for i in range(len(asset_ids)):
            for j in range(i + 1, len(asset_ids)):
                existing = await rels.find_one({
                    "source_asset_id": asset_ids[i],
                    "target_asset_id": asset_ids[j],
                    "relationship_type": "same_ip",
                })
                if not existing:
                    await rels.insert_one({
                        "source_asset_id": asset_ids[i],
                        "target_asset_id": asset_ids[j],
                        "relationship_type": "same_ip",
                        "discovered_at": now,
                    })
                    created += 1

    # ── Parent domain relationships ─────────────────────────────────────
    subdomain_to_id: dict[str, str] = {}
    for asset in all_assets:
        subdomain_to_id[asset["subdomain"]] = str(asset["_id"])

    for asset in all_assets:
        subdomain = asset["subdomain"]
        parts = subdomain.split(".")
        if len(parts) > 2:
            parent = ".".join(parts[1:])
            if parent in subdomain_to_id:
                child_id = str(asset["_id"])
                parent_id = subdomain_to_id[parent]
                existing = await rels.find_one({
                    "source_asset_id": child_id,
                    "target_asset_id": parent_id,
                    "relationship_type": "parent_domain",
                })
                if not existing:
                    await rels.insert_one({
                        "source_asset_id": child_id,
                        "target_asset_id": parent_id,
                        "relationship_type": "parent_domain",
                        "discovered_at": now,
                    })
                    created += 1

    logger.info("Detected %d new relationships for target=%s", created, target)
    return created


async def run_full_scan(scan_id: str, target: str, modules: list[str]) -> None:
    """Execute the full scan pipeline.

    Steps:
    1. Set scan status to 'running'
    2. Run subdomain discovery
    3. Run HTTP fingerprinting (if module enabled)
    4. Run port scanning on alive hosts (if module enabled)
    5. Score all assets for risk
    6. Create snapshots
    7. Detect relationships
    8. Set scan status to 'completed'

    On failure, sets status to 'failed' with error message.

    Args:
        scan_id: MongoDB ObjectId string of the ScanJob document.
        target: Root domain to scan.
        modules: List of module names to execute.
    """
    scans = scans_collection()
    assets = assets_collection()
    oid = ObjectId(scan_id)

    logger.info("Starting full scan %s for target=%s modules=%s", scan_id, target, modules)

    try:
        # 1. Mark as running
        await scans.update_one(
            {"_id": oid},
            {"$set": {"status": "running"}},
        )

        # 2. Discovery
        subdomains = await run_discovery(target)
        logger.info("Scan %s: discovered %d subdomains", scan_id, len(subdomains))

        # 3. Fingerprinting
        if "fingerprint" in modules and subdomains:
            await run_fingerprint(subdomains)
            logger.info("Scan %s: fingerprinting complete", scan_id)

        # 4. Port scanning (only on alive hosts)
        if "ports" in modules and subdomains:
            alive_cursor = assets.find(
                {"target": target, "status": "alive"},
                {"subdomain": 1},
            )
            alive_docs = await alive_cursor.to_list(length=10000)
            alive_hosts = [doc["subdomain"] for doc in alive_docs]

            if alive_hosts:
                await run_portscan(alive_hosts)
                logger.info("Scan %s: port scanning complete for %d alive hosts", scan_id, len(alive_hosts))
            else:
                logger.info("Scan %s: no alive hosts to port scan", scan_id)

        # 5. Risk scoring
        await score_all_assets(target)
        logger.info("Scan %s: risk scoring complete", scan_id)

        # 6. Snapshots
        all_assets = await assets.find({"target": target}).to_list(length=10000)
        await create_snapshots_bulk(all_assets)
        logger.info("Scan %s: snapshots created for %d assets", scan_id, len(all_assets))

        # 7. Relationship detection
        rel_count = await _detect_relationships(target)
        logger.info("Scan %s: %d relationships detected", scan_id, rel_count)

        # 8. Mark as completed
        assets_found = await assets.count_documents({"target": target})
        await scans.update_one(
            {"_id": oid},
            {
                "$set": {
                    "status": "completed",
                    "assets_found": assets_found,
                    "completed_at": datetime.now(timezone.utc),
                }
            },
        )

        logger.info("Scan %s completed: %d assets found", scan_id, assets_found)

        # Broadcast completion via WebSocket
        await manager.broadcast({
            "type": "scan_completed",
            "scan_id": scan_id,
            "target": target,
            "assets_found": assets_found,
        })

    except Exception as exc:
        logger.error("Scan %s failed: %s", scan_id, exc, exc_info=True)

        await scans.update_one(
            {"_id": oid},
            {
                "$set": {
                    "status": "failed",
                    "error": str(exc),
                    "completed_at": datetime.now(timezone.utc),
                }
            },
        )

        # Broadcast failure via WebSocket
        await manager.broadcast({
            "type": "scan_failed",
            "scan_id": scan_id,
            "target": target,
            "error": str(exc),
        })
