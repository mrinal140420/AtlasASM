"""
Scan job Pydantic models.

Tracks the lifecycle of a scan pipeline execution (queued → running →
completed / failed).
"""

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field


class ScanCreate(BaseModel):
    """Request body for initiating a new scan.

    Attributes:
        target: Root domain to scan (e.g. 'example.com').
        modules: Pipeline modules to run. Valid values:
            'discovery', 'fingerprint', 'ports'.
    """

    target: str
    modules: list[str] = Field(
        default_factory=lambda: ["discovery", "fingerprint", "security"],
        description="Scan modules to execute.",
    )


class ScanResponse(BaseModel):
    """Response model for a scan job document."""

    id: str = Field(..., description="MongoDB ObjectId as string")
    target: str
    status: Literal["queued", "running", "completed", "failed"] = "queued"
    modules: list[str] = Field(default_factory=list)
    assets_found: int = 0
    started_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None

    model_config = {"from_attributes": True}

    @classmethod
    def from_mongo(cls, doc: dict) -> "ScanResponse":
        """Construct a ScanResponse from a raw MongoDB document."""
        doc["id"] = str(doc.pop("_id"))
        if doc.get("started_at") and doc["started_at"].tzinfo is None:
            doc["started_at"] = doc["started_at"].replace(tzinfo=timezone.utc)
        if doc.get("completed_at") and doc["completed_at"].tzinfo is None:
            doc["completed_at"] = doc["completed_at"].replace(tzinfo=timezone.utc)
        return cls(**doc)
