"""Orchestration Flow visualization endpoints (#68)."""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from dashboard_app.auth import validate_token
from dashboard_app.models import (
    OrchestrationSession,
    OrchestrationTraceResponse,
    RecentSessionsResponse,
    TraceSpan,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/dashboard/orchestration", tags=["orchestration"])


def _get_appinsights():
    from dashboard_app.app import _appinsights
    return _appinsights


@router.get("/recent", response_model=RecentSessionsResponse)
async def get_recent_sessions(
    minutes: int = Query(30, ge=5, le=120),
    _claims: dict[str, Any] = Depends(validate_token),
):
    """Get recent orchestration sessions for the flow panel."""
    ai = _get_appinsights()
    if ai is None:
        raise HTTPException(status_code=503, detail="App Insights not available")

    try:
        rows = ai.get_recent_orchestration_sessions(minutes=minutes, limit=20)
        sessions = [
            OrchestrationSession(
                operationId=row.get("operation_Id", ""),
                timestamp=str(row.get("timestamp", "")),
                durationMs=row.get("duration", 0),
                success=row.get("success", True),
                agentsInvolved=[row.get("cloud_RoleName", "")],
            )
            for row in rows
        ]
        return RecentSessionsResponse(sessions=sessions, count=len(sessions))
    except Exception:
        logger.exception("Failed to query recent orchestration sessions")
        raise HTTPException(status_code=500, detail="Failed to query orchestration sessions")


@router.get("/trace/{operation_id}", response_model=OrchestrationTraceResponse)
async def get_trace(
    operation_id: str,
    _claims: dict[str, Any] = Depends(validate_token),
):
    """Get full distributed trace for a single orchestration session."""
    ai = _get_appinsights()
    if ai is None:
        raise HTTPException(status_code=503, detail="App Insights not available")

    try:
        rows = ai.get_orchestration_trace(operation_id)
        spans = [
            TraceSpan(
                timestamp=str(row.get("timestamp", "")),
                itemType=row.get("itemType", ""),
                name=row.get("name", ""),
                cloudRoleName=row.get("cloud_RoleName", ""),
                durationMs=row.get("duration", 0),
                success=row.get("success", True),
                resultCode=str(row.get("resultCode", "")),
            )
            for row in rows
        ]
        return OrchestrationTraceResponse(
            operationId=operation_id,
            spans=spans,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("Failed to query trace %s", operation_id)
        raise HTTPException(status_code=500, detail="Failed to query trace")


@router.get("/history", response_model=RecentSessionsResponse)
async def get_history(
    start_minutes_ago: int = Query(60, ge=5, le=1440, alias="startMinutesAgo"),
    end_minutes_ago: int = Query(0, ge=0, le=1440, alias="endMinutesAgo"),
    _claims: dict[str, Any] = Depends(validate_token),
):
    """Get orchestration sessions within a custom time range."""
    ai = _get_appinsights()
    if ai is None:
        raise HTTPException(status_code=503, detail="App Insights not available")

    try:
        rows = ai.get_orchestration_sessions_by_range(
            start_minutes_ago=start_minutes_ago,
            end_minutes_ago=end_minutes_ago,
            limit=50,
        )
        sessions = [
            OrchestrationSession(
                operationId=row.get("operation_Id", ""),
                timestamp=str(row.get("timestamp", "")),
                durationMs=row.get("duration", 0),
                success=row.get("success", True),
                agentsInvolved=row.get("agentsInvolved", []),
            )
            for row in rows
        ]
        return RecentSessionsResponse(sessions=sessions, count=len(sessions))
    except Exception:
        logger.exception("Failed to query orchestration history")
        raise HTTPException(status_code=500, detail="Failed to query orchestration history")
