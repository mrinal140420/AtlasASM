"""
Scan pipeline orchestrator.

Coordinates the fast, high-signal SaaS scan lifecycle:
discovery → DNS/TLS/HTTP surface analysis → risk scoring → snapshots →
relationship detection → WebSocket broadcast.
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
from tasks.risk_scorer import score_all_assets
from monitoring.snapshotter import create_snapshots_bulk
from websocket_manager import manager

logger = logging.getLogger(__name__)


async def _detect_relationships(target: str) -> int:
    """Detect and store relationships between assets for a target.

    Skips ``same_ip`` edges for shared CDN edge IPs to avoid false correlations.
    """
    assets = assets_collection()
    rels = relationships_collection()

    all_assets = await assets.find({"target": target}).to_list(length=10000)
    if not all_assets:
        return 0

    created = 0
    now = datetime.now(timezone.utc)

    # ── Same IP relationships (excluding CDN edge nodes) ────────────────
    ip_to_assets: dict[str, list[str]] = defaultdict(list)
    for asset in all_assets:
        if asset.get("cdn_provider"):
            continue
        asset_id = str(asset["_id"])
        for ip in asset.get("ip_addresses", []):
            ip_to_assets[ip].append(asset_id)

    for ip, asset_ids in ip_to_assets.items():
        if len(asset_ids) < 2:
            continue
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
    subdomain_to_id: dict[str, str] = {
        asset["subdomain"]: str(asset["_id"]) for asset in all_assets
    }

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
    """Execute the fast, high-signal scan pipeline."""
    scans = scans_collection()
    assets = assets_collection()
    oid = ObjectId(scan_id)

    logger.info("Starting scan %s for target=%s modules=%s", scan_id, target, modules)

    try:
        await scans.update_one({"_id": oid}, {"$set": {"status": "running"}})

        # 1. Discovery
        subdomains = await run_discovery(target)
        logger.info("Scan %s: discovered %d subdomains", scan_id, len(subdomains))

        # 2. Fingerprinting + DNS/TLS/Headers/Cookies/Secrets/Paths
        run_sec = ("security" in modules) or ("ports" in modules) or ("fingerprint" in modules)
        if ("fingerprint" in modules or "security" in modules) and subdomains:
            await run_fingerprint(
                subdomains,
                target=target,
                run_security_checks=run_sec,
            )
            logger.info("Scan %s: surface analysis complete", scan_id)

        # 3. Risk scoring
        await score_all_assets(target)
        logger.info("Scan %s: risk scoring complete", scan_id)

        # 4. Change-only snapshots
        all_assets = await assets.find({"target": target}).to_list(length=10000)
        snap_count = await create_snapshots_bulk(all_assets, only_if_changed=True)
        logger.info("Scan %s: %d snapshots created", scan_id, snap_count)

        # 5. Relationship detection
        rel_count = await _detect_relationships(target)
        logger.info("Scan %s: %d relationships detected", scan_id, rel_count)

        # 6. Mark as completed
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
        await manager.broadcast({
            "type": "scan_failed",
            "scan_id": scan_id,
            "target": target,
            "error": str(exc),
        })
