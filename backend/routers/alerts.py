"""
Alerts router.

Provides paginated, filterable alert listing and a dismiss endpoint.
"""

import logging
from typing import Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, Query

from database.connection import alerts_collection
from models.alert import AlertResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("")
async def list_alerts(
    target: Optional[str] = Query(None, description="Filter by root domain"),
    severity: Optional[str] = Query(None, description="Filter by severity level"),
    dismissed: Optional[bool] = Query(None, description="Filter by dismissed status"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
) -> dict:
    """List alerts with optional filtering and pagination.

    Returns:
        Dictionary with ``items``, ``total``, ``page``, ``limit``, ``pages``.
    """
    alerts = alerts_collection()
    query: dict = {}

    if target:
        query["target"] = target
    if severity:
        query["severity"] = severity
    if dismissed is not None:
        query["dismissed"] = dismissed

    total = await alerts.count_documents(query)
    skip = (page - 1) * limit

    cursor = alerts.find(query).sort("created_at", -1).skip(skip).limit(limit)
    docs = await cursor.to_list(length=limit)
    items = [AlertResponse.from_mongo(doc) for doc in docs]

    pages = max(1, (total + limit - 1) // limit)

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": pages,
    }


@router.post("/{alert_id}/dismiss")
async def dismiss_alert(alert_id: str) -> dict:
    """Dismiss an alert by setting dismissed=true.

    Args:
        alert_id: The MongoDB ObjectId of the alert to dismiss.

    Raises:
        HTTPException 400: If the alert ID format is invalid.
        HTTPException 404: If no alert with that ID exists.
    """
    try:
        oid = ObjectId(alert_id)
    except (InvalidId, Exception):
        raise HTTPException(status_code=400, detail="Invalid alert ID format")

    result = await alerts_collection().update_one(
        {"_id": oid},
        {"$set": {"dismissed": True}},
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Alert not found")

    logger.info("Alert %s dismissed", alert_id)
    return {"id": alert_id, "dismissed": True}
