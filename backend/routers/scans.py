"""
Scan management router.

Allows initiating new scans, querying scan status, and listing scan history.
"""

import logging
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query

from database.connection import scans_collection
from models.scan import ScanCreate, ScanResponse
from tasks.orchestrator import run_full_scan

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/scans", tags=["scans"])


@router.post("")
async def create_scan(body: ScanCreate, background_tasks: BackgroundTasks) -> dict:
    """Initiate a new scan pipeline.

    Creates a ScanJob document in 'queued' state and launches the full scan
    pipeline as a FastAPI BackgroundTask.

    Returns:
        Dictionary with ``scan_id`` and ``status``.
    """
    scans = scans_collection()

    scan_doc = {
        "target": body.target,
        "status": "queued",
        "modules": body.modules,
        "assets_found": 0,
        "started_at": datetime.now(timezone.utc),
        "completed_at": None,
        "error": None,
    }
    result = await scans.insert_one(scan_doc)
    scan_id = str(result.inserted_id)

    logger.info("Scan %s queued for target=%s modules=%s", scan_id, body.target, body.modules)

    # Launch the pipeline in the background
    background_tasks.add_task(run_full_scan, scan_id, body.target, body.modules)

    return {"scan_id": scan_id, "status": "queued"}


@router.get("/{scan_id}")
async def get_scan(scan_id: str) -> ScanResponse:
    """Retrieve the current status of a scan job.

    Raises:
        HTTPException 400: If the scan ID format is invalid.
        HTTPException 404: If no scan with that ID exists.
    """
    try:
        oid = ObjectId(scan_id)
    except (InvalidId, Exception):
        raise HTTPException(status_code=400, detail="Invalid scan ID format")

    doc = await scans_collection().find_one({"_id": oid})
    if doc is None:
        raise HTTPException(status_code=404, detail="Scan not found")

    return ScanResponse.from_mongo(doc)


@router.get("")
async def list_scans(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
) -> dict:
    """List scan history, paginated, sorted by started_at descending.

    Returns:
        Dictionary with ``items``, ``total``, ``page``, ``limit``, ``pages``.
    """
    scans = scans_collection()
    total = await scans.count_documents({})
    skip = (page - 1) * limit

    cursor = scans.find({}).sort("started_at", -1).skip(skip).limit(limit)
    docs = await cursor.to_list(length=limit)
    items = [ScanResponse.from_mongo(doc) for doc in docs]

    pages = max(1, (total + limit - 1) // limit)

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": pages,
    }
