"""
Asset Pydantic models.

Defines the input (create/upsert) and response models for discovered assets.
"""

from datetime import datetime, timezone
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class AssetCreate(BaseModel):
    """Model for creating or upserting an asset document."""

    target: str
    subdomain: str
    ip_addresses: list[str] = Field(default_factory=list)
    cname: Optional[str] = None
    cdn_provider: Optional[str] = None
    status: Literal["alive", "dead", "unknown"] = "unknown"
    http_status_code: Optional[int] = None
    title: Optional[str] = None
    tech_stack: list[str] = Field(default_factory=list)
    service_stack: dict[str, list[str]] = Field(default_factory=dict)
    open_ports: list[int] = Field(default_factory=list)
    services: dict[str, str] = Field(default_factory=dict)
    tls_info: Optional[dict[str, Any]] = None
    tls_expiry_days: Optional[int] = None
    security_headers: Optional[dict[str, Any]] = None
    security_header_grade: Optional[str] = None
    cookie_issues: list[dict[str, Any]] = Field(default_factory=list)
    exposed_secrets: list[dict[str, Any]] = Field(default_factory=list)
    exposed_paths: list[dict[str, Any]] = Field(default_factory=list)
    takeover_risk: Optional[dict[str, Any]] = None
    finding_status: dict[str, str] = Field(default_factory=dict)
    risk_score: int = Field(default=0, ge=0, le=100)
    risk_factors: list[str] = Field(default_factory=list)
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    tags: list[str] = Field(default_factory=list)


class AssetResponse(BaseModel):
    """Response model for an asset document."""

    id: str = Field(..., description="MongoDB ObjectId as string")
    target: str
    subdomain: str
    ip_addresses: list[str] = Field(default_factory=list)
    cname: Optional[str] = None
    cdn_provider: Optional[str] = None
    status: Literal["alive", "dead", "unknown"] = "unknown"
    http_status_code: Optional[int] = None
    title: Optional[str] = None
    tech_stack: list[str] = Field(default_factory=list)
    service_stack: dict[str, list[str]] = Field(default_factory=dict)
    open_ports: list[int] = Field(default_factory=list)
    services: dict[str, str] = Field(default_factory=dict)
    tls_info: Optional[dict[str, Any]] = None
    tls_expiry_days: Optional[int] = None
    security_headers: Optional[dict[str, Any]] = None
    security_header_grade: Optional[str] = None
    cookie_issues: list[dict[str, Any]] = Field(default_factory=list)
    exposed_secrets: list[dict[str, Any]] = Field(default_factory=list)
    exposed_paths: list[dict[str, Any]] = Field(default_factory=list)
    takeover_risk: Optional[dict[str, Any]] = None
    finding_status: dict[str, str] = Field(default_factory=dict)
    risk_score: int = Field(default=0, ge=0, le=100)
    risk_factors: list[str] = Field(default_factory=list)
    first_seen: datetime
    last_seen: datetime
    tags: list[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}

    @classmethod
    def from_mongo(cls, doc: dict) -> "AssetResponse":
        """Construct an AssetResponse from a raw MongoDB document."""
        doc["id"] = str(doc.pop("_id"))
        if doc.get("first_seen") and doc["first_seen"].tzinfo is None:
            doc["first_seen"] = doc["first_seen"].replace(tzinfo=timezone.utc)
        if doc.get("last_seen") and doc["last_seen"].tzinfo is None:
            doc["last_seen"] = doc["last_seen"].replace(tzinfo=timezone.utc)
        return cls(**doc)
