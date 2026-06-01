"""AtlasASM — FastAPI Application Entrypoint."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database.connection import connect_db, close_db
from database.indexes import ensure_indexes
from scheduler import start_scheduler, stop_scheduler
from websocket_manager import manager
from routers import health, dashboard, assets, scans, graph, alerts

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown."""
    logger.info("Starting AtlasASM...")
    await connect_db()
    await ensure_indexes()
    start_scheduler()
    logger.info("AtlasASM started successfully.")
    yield
    logger.info("Shutting down AtlasASM...")
    stop_scheduler()
    await close_db()
    logger.info("AtlasASM shut down.")


app = FastAPI(
    title="AtlasASM",
    description="Attack Surface Management Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
origins = [o.strip() for o in settings.CORS_ORIGINS.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(health.router)
app.include_router(dashboard.router, prefix="/api/v1", tags=["dashboard"])
app.include_router(assets.router, prefix="/api/v1", tags=["assets"])
app.include_router(scans.router, prefix="/api/v1", tags=["scans"])
app.include_router(graph.router, prefix="/api/v1", tags=["graph"])
app.include_router(alerts.router, prefix="/api/v1", tags=["alerts"])


@app.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket):
    """WebSocket endpoint for real-time alert notifications."""
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()  # Keep connection alive
    except WebSocketDisconnect:
        manager.disconnect(websocket)
