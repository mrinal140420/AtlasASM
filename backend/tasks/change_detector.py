"""
Change detection task.

Compares current asset state against yesterday's snapshots to detect
meaningful changes and generate alerts. Runs daily via APScheduler.
"""

import logging
import sys
import os
from datetime import datetime, timedelta, timezone

from database.connection import assets_collection, snapshots_collection, alerts_collection
from tasks.alerter import send_telegram
from websocket_manager import manager

# Ensure risk_engine is importable
_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

logger = logging.getLogger(__name__)


async def run_daily_diff() -> int:
    """Compare current assets against yesterday's snapshots and create alerts.

    Detects the following changes:
    - **new_asset**: Asset has no snapshot from yesterday (newly discovered).
    - **new_port**: Port in current open_ports not present in yesterday's snapshot.
    - **risk_increase**: Risk score increased by more than 15 points.
    - **asset_gone**: Status changed from alive to dead.

    For critical and high severity alerts, sends a Telegram notification.

    Returns:
        Number of alerts created.
    """
    logger.info("Starting daily diff / change detection ...")

    assets = assets_collection()
    snapshots = snapshots_collection()
    alerts = alerts_collection()

    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
    now = datetime.now(timezone.utc)

    all_assets = await assets.find({}).to_list(length=50000)
    alerts_created = 0

    for asset in all_assets:
        asset_id = str(asset["_id"])
        subdomain = asset.get("subdomain", "unknown")
        target = asset.get("target", "unknown")

        # Load yesterday's snapshot
        snapshot = await snapshots.find_one({
            "asset_id": asset_id,
            "snapshot_date": yesterday,
        })

        alert_docs: list[dict] = []

        if snapshot is None:
            # ── New asset ───────────────────────────────────────────────
            alert_docs.append({
                "asset_id": asset_id,
                "target": target,
                "type": "new_asset",
                "severity": "info",
                "message": f"New asset discovered: {subdomain}",
                "dismissed": False,
                "created_at": now,
            })
        else:
            prev_state = snapshot.get("state", {})

            # ── New ports ───────────────────────────────────────────────
            current_ports = set(asset.get("open_ports", []))
            previous_ports = set(prev_state.get("open_ports", []))
            new_ports = current_ports - previous_ports

            if new_ports:
                severity = "high" if any(p in {3306, 5432, 27017, 6379, 1433} for p in new_ports) else "medium"
                alert_docs.append({
                    "asset_id": asset_id,
                    "target": target,
                    "type": "new_port",
                    "severity": severity,
                    "message": (
                        f"New open port(s) detected on {subdomain}: "
                        f"{', '.join(str(p) for p in sorted(new_ports))}"
                    ),
                    "dismissed": False,
                    "created_at": now,
                })

            # ── Risk increase ───────────────────────────────────────────
            current_risk = asset.get("risk_score", 0)
            previous_risk = prev_state.get("risk_score", 0)
            risk_delta = current_risk - previous_risk

            if risk_delta > 15:
                severity = "critical" if current_risk >= 90 else "high" if current_risk >= 70 else "medium"
                alert_docs.append({
                    "asset_id": asset_id,
                    "target": target,
                    "type": "risk_increase",
                    "severity": severity,
                    "message": (
                        f"Risk score increased by {risk_delta} on {subdomain}: "
                        f"{previous_risk} → {current_risk}"
                    ),
                    "dismissed": False,
                    "created_at": now,
                })

            # ── Asset gone ──────────────────────────────────────────────
            current_status = asset.get("status", "unknown")
            previous_status = prev_state.get("status", "unknown")

            if previous_status == "alive" and current_status == "dead":
                alert_docs.append({
                    "asset_id": asset_id,
                    "target": target,
                    "type": "asset_gone",
                    "severity": "medium",
                    "message": f"Asset went offline: {subdomain}",
                    "dismissed": False,
                    "created_at": now,
                })

        # Insert alerts and notify
        for alert_doc in alert_docs:
            await alerts.insert_one(alert_doc)
            alerts_created += 1

            # Broadcast via WebSocket
            broadcast_doc = {**alert_doc}
            broadcast_doc["created_at"] = broadcast_doc["created_at"].isoformat()
            await manager.broadcast({"type": "alert", "alert": broadcast_doc})

            # Telegram for critical/high
            if alert_doc["severity"] in ("critical", "high"):
                await send_telegram(
                    f"🚨 [{alert_doc['severity'].upper()}] {alert_doc['message']}"
                )

    logger.info("Daily diff complete: %d alerts created", alerts_created)
    return alerts_created
