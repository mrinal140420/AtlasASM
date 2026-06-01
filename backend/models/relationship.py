"""
Relationship Pydantic models.

Relationships connect two assets via a discovered relationship such as
shared IP address, shared TLS certificate, CNAME chain, or parent domain.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RelationshipCreate(BaseModel):
    """Model for creating a relationship document.

    Attributes:
        source_asset_id: ObjectId (as str) of the source asset.
        target_asset_id: ObjectId (as str) of the target asset.
        relationship_type: Kind of relationship discovered.
        discovered_at: When the relationship was identified.
    """

    source_asset_id: str
    target_asset_id: str
    relationship_type: Literal["same_ip", "same_cert", "cname_chain", "parent_domain"]
    discovered_at: datetime = Field(default_factory=datetime.utcnow)


class RelationshipResponse(BaseModel):
    """Response model for a relationship document."""

    id: str = Field(..., description="MongoDB ObjectId as string")
    source_asset_id: str
    target_asset_id: str
    relationship_type: Literal["same_ip", "same_cert", "cname_chain", "parent_domain"]
    discovered_at: datetime

    model_config = {"from_attributes": True}

    @classmethod
    def from_mongo(cls, doc: dict) -> "RelationshipResponse":
        """Construct a RelationshipResponse from a raw MongoDB document."""
        doc["id"] = str(doc.pop("_id"))
        return cls(**doc)
