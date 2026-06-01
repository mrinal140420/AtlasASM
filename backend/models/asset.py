"""
Asset Pydantic models.

Defines the input (create/upsert) and response models for discovered assets
(subdomains, IPs, services, risk information).
"""

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field


class AssetCreate(BaseModel):
    """Model for creating or upserting an asset document.

    Attributes:
        target: The root domain this asset belongs to (e.g. 'example.com').
        subdomain: The fully qualified subdomain (e.g. 'api.example.com').
        ip_addresses: Resolved IP addresses.
        status: Liveness status of the host.
        http_status_code: HTTP response code if probed.
        title: Page title from HTTP response.
        tech_stack: Detected technologies.
        open_ports: List of open TCP ports.
        services: Mapping of port number (as str) to service name.
        risk_score: Computed risk score (0-100).
        risk_factors: Names of triggered risk rules.
        first_seen: When this asset was first discovered.
        last_seen: When this asset was last observed alive.
        tags: User or auto-generated tags (e.g. 'admin', 'staging').
    """

    target: str
    subdomain: str
    ip_addresses: list[str] = Field(default_factory=list)
    status: Literal["alive", "dead", "unknown"] = "unknown"
    http_status_code: Optional[int] = None
    title: Optional[str] = None
    tech_stack: list[str] = Field(default_factory=list)
    open_ports: list[int] = Field(default_factory=list)
    services: dict[str, str] = Field(default_factory=dict)
    risk_score: int = Field(default=0, ge=0, le=100)
    risk_factors: list[str] = Field(default_factory=list)
    first_seen: datetime = Field(default_factory=datetime.utcnow)
    last_seen: datetime = Field(default_factory=datetime.utcnow)
    tags: list[str] = Field(default_factory=list)

    model_config = {"json_schema_extra": {
        "example": {
            "target": "example.com",
            "subdomain": "api.example.com",
            "ip_addresses": ["93.184.216.34"],
            "status": "alive",
            "http_status_code": 200,
            "title": "API Gateway",
            "tech_stack": ["Nginx/1.21.0", "Python"],
            "open_ports": [80, 443],
            "services": {"80": "http", "443": "https"},
            "risk_score": 35,
            "risk_factors": ["open_ssh_port"],
            "tags": ["api"],
        }
    }}


class AssetResponse(BaseModel):
    """Response model for an asset document.

    The MongoDB ObjectId is converted to a string field ``id``.
    """

    id: str = Field(..., description="MongoDB ObjectId as string")
    target: str
    subdomain: str
    ip_addresses: list[str] = Field(default_factory=list)
    status: Literal["alive", "dead", "unknown"] = "unknown"
    http_status_code: Optional[int] = None
    title: Optional[str] = None
    tech_stack: list[str] = Field(default_factory=list)
    open_ports: list[int] = Field(default_factory=list)
    services: dict[str, str] = Field(default_factory=dict)
    risk_score: int = Field(default=0, ge=0, le=100)
    risk_factors: list[str] = Field(default_factory=list)
    first_seen: datetime
    last_seen: datetime
    tags: list[str] = Field(default_factory=list)

    model_config = {"from_attributes": True}

    @classmethod
    def from_mongo(cls, doc: dict) -> "AssetResponse":
        """Construct an AssetResponse from a raw MongoDB document.

        Converts ``_id`` (ObjectId) to the string ``id`` field.
        """
        doc["id"] = str(doc.pop("_id"))
        if doc.get("first_seen") and doc["first_seen"].tzinfo is None:
            doc["first_seen"] = doc["first_seen"].replace(tzinfo=timezone.utc)
        if doc.get("last_seen") and doc["last_seen"].tzinfo is None:
            doc["last_seen"] = doc["last_seen"].replace(tzinfo=timezone.utc)
        return cls(**doc)
