"""
Snapshot Pydantic models.

A snapshot captures the full state of an asset at a point in time (daily).
Used by the change detector to identify differences across days.
"""

from pydantic import BaseModel, Field


class SnapshotCreate(BaseModel):
    """Model for creating a snapshot document.

    Attributes:
        asset_id: ObjectId (as str) of the asset being snapshot.
        snapshot_date: Date string in YYYY-MM-DD format.
        state: Full serialised state of the asset at snapshot time.
    """

    asset_id: str
    snapshot_date: str  # YYYY-MM-DD
    state: dict


class SnapshotResponse(BaseModel):
    """Response model for a snapshot document."""

    id: str = Field(..., description="MongoDB ObjectId as string")
    asset_id: str
    snapshot_date: str
    state: dict

    model_config = {"from_attributes": True}

    @classmethod
    def from_mongo(cls, doc: dict) -> "SnapshotResponse":
        """Construct a SnapshotResponse from a raw MongoDB document."""
        doc["id"] = str(doc.pop("_id"))
        return cls(**doc)
