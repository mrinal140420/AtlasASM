"""
Dashboard statistics router.

Aggregates key metrics from the assets and alerts collections for the
front-end dashboard overview.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Query

from database.connection import assets_collection, alerts_collection

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
async def get_dashboard_stats(
    target: Optional[str] = Query(None, description="Filter stats by root domain"),
) -> dict:
    """Aggregate dashboard statistics.

    Args:
        target: Optional root domain to scope the statistics to.

    Returns:
        Dictionary containing counts and breakdowns for the dashboard.
    """
    assets = assets_collection()
    alerts_col = alerts_collection()

    # Base filter
    asset_filter: dict = {}
    alert_filter: dict = {}
    if target:
        asset_filter["target"] = target
        alert_filter["target"] = target

    # ── Asset counts ────────────────────────────────────────────────────
    total_assets = await assets.count_documents(asset_filter)
    alive_hosts = await assets.count_documents({**asset_filter, "status": "alive"})
    dead_hosts = await assets.count_documents({**asset_filter, "status": "dead"})

    # Total open ports — aggregate sum of array lengths
    port_pipeline = [
        {"$match": asset_filter},
        {
            "$group": {
                "_id": None,
                "total_open_ports": {"$sum": {"$size": {"$ifNull": ["$open_ports", []]}}},
            }
        },
    ]
    port_cursor = assets.aggregate(port_pipeline)
    port_result = await port_cursor.to_list(length=1)
    total_open_ports = port_result[0]["total_open_ports"] if port_result else 0

    # ── Risk breakdown ──────────────────────────────────────────────────
    critical_assets = await assets.count_documents({**asset_filter, "risk_score": {"$gte": 90}})
    high_assets = await assets.count_documents(
        {**asset_filter, "risk_score": {"$gte": 70, "$lt": 90}}
    )
    medium_assets = await assets.count_documents(
        {**asset_filter, "risk_score": {"$gte": 50, "$lt": 70}}
    )

    # ── New assets in the last 24 hours ─────────────────────────────────
    cutoff_24h = datetime.now(timezone.utc) - timedelta(hours=24)
    new_assets_24h = await assets.count_documents(
        {**asset_filter, "first_seen": {"$gte": cutoff_24h}}
    )

    # ── Alert counts ────────────────────────────────────────────────────
    active_alerts = await alerts_col.count_documents({**alert_filter, "dismissed": False})
    dismissed_alerts = await alerts_col.count_documents({**alert_filter, "dismissed": True})

    return {
        "total_assets": total_assets,
        "alive_hosts": alive_hosts,
        "dead_hosts": dead_hosts,
        "total_open_ports": total_open_ports,
        "critical_assets": critical_assets,
        "high_assets": high_assets,
        "medium_assets": medium_assets,
        "new_assets_24h": new_assets_24h,
        "active_alerts": active_alerts,
        "dismissed_alerts": dismissed_alerts,
    }
