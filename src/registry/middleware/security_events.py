"""Security event logging middleware.

Task: T054 (Phase 7 — US5)

Logs structured security events for:
- Failed authentication attempts
- Unauthorised topic access
- Content Safety blocks

Events include caller identity, attempted resource, timestamp, and
denial reason for ops team investigation via Log Analytics (FR-021).
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

logger = logging.getLogger("avis.security")


class SecurityEventType(str, Enum):
    """Types of security events."""

    AUTH_FAILURE = "AuthenticationFailure"
    AUTH_SUCCESS = "AuthenticationSuccess"
    UNAUTHORISED_ACCESS = "UnauthorisedAccess"
    CONTENT_BLOCKED = "ContentBlocked"
    TOKEN_EXPIRED = "TokenExpired"
    INVALID_TOKEN = "InvalidToken"


class SecurityEvent(BaseModel):
    """Structured security event for Log Analytics ingestion."""

    event_id: UUID = Field(
        default_factory=uuid4,
        alias="eventId",
    )
    event_type: SecurityEventType = Field(
        ..., alias="eventType"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    caller_identity: Optional[str] = Field(
        default=None,
        alias="callerIdentity",
        description="Entra ID object ID or IP address of the caller",
    )
    attempted_resource: Optional[str] = Field(
        default=None,
        alias="attemptedResource",
        description="Resource path or topic name that was accessed",
    )
    denial_reason: Optional[str] = Field(
        default=None,
        alias="denialReason",
        description="Reason for the denial",
    )
    correlation_id: Optional[str] = Field(
        default=None,
        alias="correlationId",
    )
    client_ip: Optional[str] = Field(
        default=None,
        alias="clientIp",
    )
    http_method: Optional[str] = Field(
        default=None,
        alias="httpMethod",
    )
    http_path: Optional[str] = Field(
        default=None,
        alias="httpPath",
    )


class SecurityEventLogger:
    """Logger for structured security events.

    Emits security events as structured JSON logs that can be
    ingested by Azure Monitor / Log Analytics for investigation
    and alerting.
    """

    def log_auth_failure(
        self,
        *,
        caller_identity: Optional[str] = None,
        resource: str,
        reason: str,
        correlation_id: Optional[str] = None,
        client_ip: Optional[str] = None,
        method: Optional[str] = None,
        path: Optional[str] = None,
    ) -> None:
        """Log a failed authentication attempt."""
        event = SecurityEvent(
            eventType=SecurityEventType.AUTH_FAILURE,
            callerIdentity=caller_identity,
            attemptedResource=resource,
            denialReason=reason,
            correlationId=correlation_id,
            clientIp=client_ip,
            httpMethod=method,
            httpPath=path,
        )
        logger.warning(
            "SECURITY_EVENT: %s",
            event.model_dump_json(by_alias=True, exclude_none=True),
        )

    def log_unauthorised_access(
        self,
        *,
        caller_identity: str,
        resource: str,
        reason: str,
        correlation_id: Optional[str] = None,
    ) -> None:
        """Log an unauthorised topic access attempt."""
        event = SecurityEvent(
            eventType=SecurityEventType.UNAUTHORISED_ACCESS,
            callerIdentity=caller_identity,
            attemptedResource=resource,
            denialReason=reason,
            correlationId=correlation_id,
        )
        logger.warning(
            "SECURITY_EVENT: %s",
            event.model_dump_json(by_alias=True, exclude_none=True),
        )

    def log_content_blocked(
        self,
        *,
        caller_identity: str,
        resource: str,
        categories: list[str],
        correlation_id: Optional[str] = None,
    ) -> None:
        """Log a Content Safety block event."""
        event = SecurityEvent(
            eventType=SecurityEventType.CONTENT_BLOCKED,
            callerIdentity=caller_identity,
            attemptedResource=resource,
            denialReason=f"Blocked categories: {', '.join(categories)}",
            correlationId=correlation_id,
        )
        logger.warning(
            "SECURITY_EVENT: %s",
            event.model_dump_json(by_alias=True, exclude_none=True),
        )

    def log_auth_success(
        self,
        *,
        caller_identity: str,
        resource: str,
        correlation_id: Optional[str] = None,
    ) -> None:
        """Log a successful authentication (for audit trail)."""
        event = SecurityEvent(
            eventType=SecurityEventType.AUTH_SUCCESS,
            callerIdentity=caller_identity,
            attemptedResource=resource,
            correlationId=correlation_id,
        )
        logger.info(
            "SECURITY_EVENT: %s",
            event.model_dump_json(by_alias=True, exclude_none=True),
        )
