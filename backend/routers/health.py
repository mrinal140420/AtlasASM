"""
Health check router.

Provides a lightweight endpoint for load balancers, container orchestrators,
and uptime monitors to verify the service is running.
"""

from datetime import datetime, timezone

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check() -> dict:
    """Return current service health status.

    Returns:
        dict with status, ISO-8601 timestamp, and version string.
    """
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0",
    }
