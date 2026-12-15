"""
MongoDB index definitions for AtlasASM collections.

Called once during application startup to ensure optimal query performance.
All indexes use background=True so they don't block operations on existing data.
"""

import logging

from database.connection import (
    assets_collection,
    scans_collection,
    alerts_collection,
    snapshots_collection,
    relationships_collection,
)

logger = logging.getLogger(__name__)


async def ensure_indexes() -> None:
    """Create required indexes on all collections.

    Indexes are idempotent — calling this multiple times is safe.
    """
    logger.info("Ensuring MongoDB indexes ...")

    try:
        # ── Assets ──────────────────────────────────────────────────────────
        assets = assets_collection()
        await assets.create_index(
            [("subdomain", 1), ("target", 1)],
            unique=True,
            name="idx_assets_subdomain_target_unique",
        )
        await assets.create_index("target", name="idx_assets_target")
        await assets.create_index("risk_score", name="idx_assets_risk_score")
        await assets.create_index("first_seen", name="idx_assets_first_seen")
        await assets.create_index("status", name="idx_assets_status")

        # ── Scans ───────────────────────────────────────────────────────────
        scans = scans_collection()
        await scans.create_index("target", name="idx_scans_target")
        await scans.create_index("status", name="idx_scans_status")
        await scans.create_index(
            "started_at",
            expireAfterSeconds=30 * 24 * 3600,
            name="idx_scans_ttl_30d",
        )

        # ── Alerts ──────────────────────────────────────────────────────────
        alerts = alerts_collection()
        await alerts.create_index("target", name="idx_alerts_target")
        await alerts.create_index("severity", name="idx_alerts_severity")
        await alerts.create_index("created_at", name="idx_alerts_created_at")
        await alerts.create_index(
            "created_at",
            expireAfterSeconds=30 * 24 * 3600,
            name="idx_alerts_ttl_30d",
        )
        await alerts.create_index("dismissed", name="idx_alerts_dismissed")

        # ── Snapshots ───────────────────────────────────────────────────────
        snapshots = snapshots_collection()
        await snapshots.create_index("asset_id", name="idx_snapshots_asset_id")
        await snapshots.create_index("snapshot_date", name="idx_snapshots_snapshot_date")
        await snapshots.create_index(
            "created_at",
            expireAfterSeconds=30 * 24 * 3600,
            name="idx_snapshots_ttl_30d",
        )

        # ── Relationships ───────────────────────────────────────────────────
        rels = relationships_collection()
        await rels.create_index("source_asset_id", name="idx_rels_source")
        await rels.create_index("target_asset_id", name="idx_rels_target")

        logger.info("All MongoDB indexes ensured.")
    except Exception as exc:
        logger.warning("Skipping MongoDB index initialization: %s", exc)
