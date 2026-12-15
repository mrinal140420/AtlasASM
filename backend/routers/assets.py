"""
Assets CRUD router.

Provides paginated listing, single asset retrieval, and snapshot history
for discovered assets.
"""

import logging
import os
import sys
from typing import Literal, Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from database.connection import assets_collection, snapshots_collection
from models.asset import AssetResponse
from models.snapshot import SnapshotResponse

_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from risk_engine.rules import RULES_BY_NAME
from risk_engine.scorer import score_asset

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/assets", tags=["assets"])


class FindingTriageRequest(BaseModel):
    """Request body for updating a finding's triage status on an asset."""

    factor: str
    status: Literal["open", "accepted_risk", "false_positive"]


@router.get("/rules/catalog")
async def get_rules_catalog() -> dict[str, dict]:
    """Return risk rule descriptions, severities, and remediation guidance."""
    return {
        name: {
            "name": rule.name,
            "description": rule.description,
            "severity": rule.severity,
            "weight": rule.weight,
            "remediation": rule.remediation,
        }
        for name, rule in RULES_BY_NAME.items()
    }


@router.get("")
async def list_assets(
    target: Optional[str] = Query(None, description="Filter by root domain"),
    status: Optional[str] = Query(None, description="Filter by status (alive/dead/unknown)"),
    min_risk: Optional[int] = Query(None, ge=0, le=100, description="Minimum risk score"),
    max_risk: Optional[int] = Query(None, ge=0, le=100, description="Maximum risk score"),
    tech: Optional[str] = Query(None, description="Filter by technology in tech_stack"),
    sort_by: Literal["risk_score", "last_seen", "subdomain"] = Query(
        "risk_score", description="Field to sort by"
    ),
    order: Literal["asc", "desc"] = Query("desc", description="Sort order"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=1000, description="Items per page"),
) -> dict:
    """List assets with filtering, sorting, and pagination.

    Returns:
        Dictionary with ``items`` (list of AssetResponse), ``total``,
        ``page``, ``limit``, and ``pages``.
    """
    assets = assets_collection()
    query: dict = {}

    if target:
        query["target"] = target
    if status:
        query["status"] = status
    if min_risk is not None or max_risk is not None:
        risk_filter: dict = {}
        if min_risk is not None:
            risk_filter["$gte"] = min_risk
        if max_risk is not None:
            risk_filter["$lte"] = max_risk
        query["risk_score"] = risk_filter
    if tech:
        query["tech_stack"] = {"$regex": tech, "$options": "i"}

    # Sorting
    sort_direction = 1 if order == "asc" else -1
    sort_field = sort_by

    total = await assets.count_documents(query)
    skip = (page - 1) * limit

    cursor = (
        assets.find(query)
        .sort(sort_field, sort_direction)
        .skip(skip)
        .limit(limit)
    )
    docs = await cursor.to_list(length=limit)
    items = [AssetResponse.from_mongo(doc) for doc in docs]

    pages = max(1, (total + limit - 1) // limit)

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": pages,
    }


@router.get("/{asset_id}")
async def get_asset(asset_id: str) -> AssetResponse:
    """Get a single asset by its MongoDB ObjectId.

    Raises:
        HTTPException 400: If the ID format is invalid.
        HTTPException 404: If no asset with that ID exists.
    """
    try:
        oid = ObjectId(asset_id)
    except (InvalidId, Exception):
        raise HTTPException(status_code=400, detail="Invalid asset ID format")

    doc = await assets_collection().find_one({"_id": oid})
    if doc is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    return AssetResponse.from_mongo(doc)


@router.get("/{asset_id}/history")
async def get_asset_history(asset_id: str) -> list[SnapshotResponse]:
    """Get the snapshot history for an asset, newest first.

    Raises:
        HTTPException 400: If the asset ID format is invalid.
    """
    try:
        ObjectId(asset_id)  # validate format
    except (InvalidId, Exception):
        raise HTTPException(status_code=400, detail="Invalid asset ID format")

    cursor = (
        snapshots_collection()
        .find({"asset_id": asset_id})
        .sort("snapshot_date", -1)
    )
    docs = await cursor.to_list(length=365)  # up to a year of daily snapshots
    return [SnapshotResponse.from_mongo(doc) for doc in docs]


@router.patch("/{asset_id}/findings")
async def triage_asset_finding(asset_id: str, body: FindingTriageRequest) -> AssetResponse:
    """Update triage status for a risk factor on an asset and immediately re-score."""
    try:
        oid = ObjectId(asset_id)
    except (InvalidId, Exception):
        raise HTTPException(status_code=400, detail="Invalid asset ID format")

    col = assets_collection()
    doc = await col.find_one({"_id": oid})
    if doc is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    finding_status = dict(doc.get("finding_status") or {})
    finding_status[body.factor] = body.status

    doc["finding_status"] = finding_status
    new_score, new_factors = score_asset(doc)

    await col.update_one(
        {"_id": oid},
        {
            "$set": {
                "finding_status": finding_status,
                "risk_score": new_score,
                "risk_factors": new_factors,
            }
        },
    )

    updated = await col.find_one({"_id": oid})
    return AssetResponse.from_mongo(updated)
