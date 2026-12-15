"""
Risk scorer task.

Loads assets from MongoDB, scores each one via risk_engine.scorer, and updates them.
"""

import logging
import os
import sys
from datetime import datetime, timezone

from database.connection import assets_collection

_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from risk_engine.scorer import score_asset

logger = logging.getLogger(__name__)


async def score_all_assets(target: str) -> int:
    """Load all assets for a target, compute risk scores, and update MongoDB."""
    assets = assets_collection()
    cursor = assets.find({"target": target})
    docs = await cursor.to_list(length=10000)

    if not docs:
        logger.info("No assets found for target=%s — nothing to score", target)
        return 0

    scored = 0
    for doc in docs:
        try:
            asset_dict = {
                "subdomain": doc.get("subdomain", ""),
                "status": doc.get("status", "unknown"),
                "http_status_code": doc.get("http_status_code"),
                "title": doc.get("title", ""),
                "tech_stack": doc.get("tech_stack", []),
                "service_stack": doc.get("service_stack", {}),
                "open_ports": doc.get("open_ports", []),
                "services": doc.get("services", {}),
                "tags": doc.get("tags", []),
                "ip_addresses": doc.get("ip_addresses", []),
                "tls_info": doc.get("tls_info"),
                "tls_expiry_days": doc.get("tls_expiry_days"),
                "security_headers": doc.get("security_headers"),
                "security_header_grade": doc.get("security_header_grade"),
                "cookie_issues": doc.get("cookie_issues", []),
                "exposed_secrets": doc.get("exposed_secrets", []),
                "exposed_paths": doc.get("exposed_paths", []),
                "takeover_risk": doc.get("takeover_risk"),
                "finding_status": doc.get("finding_status", {}),
            }

            score, factors = score_asset(asset_dict)

            await assets.update_one(
                {"_id": doc["_id"]},
                {
                    "$set": {
                        "risk_score": score,
                        "risk_factors": factors,
                        "last_seen": datetime.now(timezone.utc),
                    }
                },
            )
            scored += 1

        except Exception as exc:
            logger.error(
                "Failed to score asset %s: %s",
                doc.get("subdomain", str(doc["_id"])),
                exc,
            )

    logger.info("Scored %d/%d assets for target=%s", scored, len(docs), target)
    return scored
