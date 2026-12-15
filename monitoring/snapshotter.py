"""Snapshotter for asset state history and change detection."""

from datetime import datetime, timezone
from database.connection import snapshots_collection


def _extract_snapshot_state(asset: dict) -> dict:
    """Extract comparable state fields from an asset document."""
    return {
        "status": asset.get("status", "unknown"),
        "http_status_code": asset.get("http_status_code"),
        "title": asset.get("title"),
        "ip_addresses": asset.get("ip_addresses", []),
        "cname": asset.get("cname"),
        "cdn_provider": asset.get("cdn_provider"),
        "tech_stack": asset.get("tech_stack", []),
        "open_ports": asset.get("open_ports", []),
        "risk_score": asset.get("risk_score", 0),
        "risk_factors": asset.get("risk_factors", []),
        "tls_expiry_days": asset.get("tls_expiry_days"),
        "security_header_grade": asset.get("security_header_grade"),
        "takeover_risk": asset.get("takeover_risk"),
    }


async def create_snapshot(asset_id: str, state_dict: dict) -> None:
    """Insert a single snapshot document into the 'snapshots' collection."""
    col = snapshots_collection()
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    await col.insert_one({
        "asset_id": str(asset_id),
        "snapshot_date": today,
        "created_at": now,
        "state": state_dict,
    })


async def create_snapshots_bulk(assets: list, only_if_changed: bool = True) -> int:
    """Insert snapshots for assets, optionally skipping unchanged states.

    Returns the number of snapshots inserted.
    """
    if not assets:
        return 0

    col = snapshots_collection()
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    docs = []

    for asset in assets:
        aid = str(asset["_id"])
        new_state = _extract_snapshot_state(asset)

        if only_if_changed:
            latest = await col.find_one(
                {"asset_id": aid},
                sort=[("snapshot_date", -1), ("_id", -1)],
            )
            if latest and latest.get("state") == new_state:
                continue

        docs.append({
            "asset_id": aid,
            "snapshot_date": today,
            "created_at": now,
            "state": new_state,
        })

    if docs:
        await col.insert_many(docs)
    return len(docs)
