"""
Graph data router.

Returns nodes (assets) and edges (relationships) for a given target domain,
suitable for rendering an interactive attack surface graph.
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from database.connection import assets_collection, relationships_collection
from models.asset import AssetResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/graph", tags=["graph"])


@router.get("")
async def get_graph(
    target: str = Query(..., description="Root domain to build the graph for"),
    min_risk: Optional[int] = Query(None, ge=0, le=100, description="Minimum risk score filter"),
) -> dict:
    """Build the asset relationship graph for a target domain.

    Args:
        target: Required root domain.
        min_risk: Optional minimum risk score to filter nodes.

    Returns:
        Dictionary with ``nodes`` and ``edges`` lists.

    Raises:
        HTTPException 400: If target is not provided (caught by Query(...)).
    """
    assets = assets_collection()
    rels = relationships_collection()

    # ── Fetch nodes ─────────────────────────────────────────────────────
    asset_filter: dict = {"target": target}
    if min_risk is not None:
        asset_filter["risk_score"] = {"$gte": min_risk}

    asset_docs = await assets.find(asset_filter).to_list(length=5000)

    nodes = []
    asset_id_set: set[str] = set()
    for doc in asset_docs:
        aid = str(doc["_id"])
        asset_id_set.add(aid)
        nodes.append({
            "id": aid,
            "label": doc.get("subdomain", ""),
            "risk_score": doc.get("risk_score", 0),
            "status": doc.get("status", "unknown"),
            "tech_stack": doc.get("tech_stack", []),
            "ip_addresses": doc.get("ip_addresses", []),
            "open_ports": doc.get("open_ports", []),
        })

    if not nodes:
        return {"nodes": [], "edges": []}

    # ── Fetch edges ─────────────────────────────────────────────────────
    # Only include relationships where both ends are in the node set
    edge_filter = {
        "$or": [
            {"source_asset_id": {"$in": list(asset_id_set)}},
            {"target_asset_id": {"$in": list(asset_id_set)}},
        ]
    }
    rel_docs = await rels.find(edge_filter).to_list(length=10000)

    edges = []
    for doc in rel_docs:
        src = doc.get("source_asset_id", "")
        tgt = doc.get("target_asset_id", "")
        # Only include edges where both endpoints are in our node set
        if src in asset_id_set and tgt in asset_id_set:
            edges.append({
                "id": str(doc["_id"]),
                "source": src,
                "target": tgt,
                "type": doc.get("relationship_type", "unknown"),
            })

    logger.info(
        "Graph for target=%s: %d nodes, %d edges", target, len(nodes), len(edges)
    )
    return {"nodes": nodes, "edges": edges}
