"""Health probe endpoints for the Dashboard."""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter()


def _get_cosmos():
    from dashboard_app.app import _cosmos
    return _cosmos


def _get_appinsights():
    from dashboard_app.app import _appinsights
    return _appinsights


@router.get("/healthz")
async def healthz():
    """Liveness probe — always 200 if the process is running."""
    return {"status": "healthy"}


@router.get("/readyz")
async def readyz():
    """Readiness probe — checks Cosmos DB connectivity."""
    cosmos = _get_cosmos()
    if cosmos is None or not cosmos.check_health():
        raise HTTPException(status_code=503, detail="Cosmos DB not ready")
    return {"status": "ready"}
