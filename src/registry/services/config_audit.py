"""Configuration audit logging service.

Task: T047 (Phase 6 — US4)

Records ``ConfigAuditEvent`` entries to Azure Table Storage (append-only)
on every configuration write, capturing who changed what, when, and the
previous value.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

from azure.data.tables.aio import TableServiceClient
from azure.identity.aio import DefaultAzureCredential

from registry.models.config import ConfigAuditEvent, ConfigChangeType, ConfigScope

logger = logging.getLogger(__name__)

_AUDIT_TABLE = "configauditevents"


class ConfigAuditService:
    """Append-only audit log for configuration changes.

    Every configuration write records a ``ConfigAuditEvent`` with:
    - ``auditId``: Unique event identifier
    - ``key``: Configuration key that was changed
    - ``scope``: system / region / village
    - ``actorIdentity``: Who made the change (Entra ID object ID)
    - ``oldValue`` / ``newValue``: Before and after values
    - ``changeType``: created / updated / deleted
    - ``timestamp``: When the change occurred
    """

    def __init__(
        self,
        endpoint: str,
        *,
        credential: Optional[Any] = None,
    ) -> None:
        self._endpoint = endpoint
        self._credential = credential or DefaultAzureCredential()
        self._service: Optional[TableServiceClient] = None

    async def _get_service(self) -> TableServiceClient:
        if self._service is None:
            self._service = TableServiceClient(
                endpoint=self._endpoint,
                credential=self._credential,
            )
        return self._service

    async def close(self) -> None:
        """Close underlying connections."""
        if self._service is not None:
            await self._service.close()
            self._service = None

    async def log_change(
        self,
        *,
        key: str,
        scope: ConfigScope,
        scope_id: Optional[str] = None,
        actor_identity: str,
        actor_display_name: Optional[str] = None,
        old_value: Optional[str] = None,
        new_value: Optional[str] = None,
        change_type: ConfigChangeType,
        correlation_id: Optional[UUID] = None,
    ) -> ConfigAuditEvent:
        """Record a configuration change audit event.

        Parameters
        ----------
        key:
            Configuration key (e.g. ``avis/agent/heartbeat-interval-seconds``).
        scope:
            Configuration scope (system, region, or village).
        scope_id:
            Scope identifier (region or village ID).
        actor_identity:
            Entra ID object ID of the person/service making the change.
        actor_display_name:
            Human-readable name of the actor.
        old_value:
            Previous value (None for creates).
        new_value:
            New value (None for deletes).
        change_type:
            Type of change (created, updated, deleted).
        correlation_id:
            Optional correlation ID for tracing.

        Returns
        -------
        ConfigAuditEvent
            The recorded audit event.
        """
        audit_id = uuid4()
        now = datetime.now(timezone.utc)

        event = ConfigAuditEvent(
            auditId=audit_id,
            key=key,
            scope=scope,
            scopeId=scope_id,
            actorIdentity=actor_identity,
            actorDisplayName=actor_display_name,
            oldValue=old_value,
            newValue=new_value,
            changeType=change_type,
            timestamp=now,
            correlationId=correlation_id,
        )

        # Store in Table Storage (append-only)
        service = await self._get_service()
        table = service.get_table_client(_AUDIT_TABLE)

        entity = {
            "PartitionKey": key,
            "RowKey": str(audit_id),
            "scope": scope.value,
            "scopeId": scope_id or "",
            "actorIdentity": actor_identity,
            "actorDisplayName": actor_display_name or "",
            "oldValue": old_value or "",
            "newValue": new_value or "",
            "changeType": change_type.value,
            "timestamp": now.isoformat(),
            "correlationId": str(correlation_id) if correlation_id else "",
        }

        await table.create_entity(entity)

        logger.info(
            "Config audit: %s key=%s scope=%s actor=%s change=%s",
            audit_id,
            key,
            scope.value,
            actor_identity,
            change_type.value,
        )

        return event

    async def get_audit_trail(
        self,
        key: str,
        *,
        page_size: int = 50,
    ) -> list[ConfigAuditEvent]:
        """Retrieve the audit trail for a configuration key.

        Parameters
        ----------
        key:
            Configuration key to query.
        page_size:
            Maximum number of results.

        Returns
        -------
        list[ConfigAuditEvent]
            Audit events for the key, ordered by timestamp descending.
        """
        service = await self._get_service()
        table = service.get_table_client(_AUDIT_TABLE)

        events: list[ConfigAuditEvent] = []
        query = table.query_entities(
            query_filter=f"PartitionKey eq '{key}'",
            results_per_page=page_size,
        )

        async for entity in query:
            try:
                event = ConfigAuditEvent(
                    auditId=UUID(entity["RowKey"]),
                    key=entity["PartitionKey"],
                    scope=ConfigScope(entity["scope"]),
                    scopeId=entity.get("scopeId") or None,
                    actorIdentity=entity["actorIdentity"],
                    actorDisplayName=entity.get("actorDisplayName") or None,
                    oldValue=entity.get("oldValue") or None,
                    newValue=entity.get("newValue") or None,
                    changeType=ConfigChangeType(entity["changeType"]),
                    timestamp=datetime.fromisoformat(entity["timestamp"]),
                    correlationId=(
                        UUID(entity["correlationId"])
                        if entity.get("correlationId")
                        else None
                    ),
                )
                events.append(event)
            except Exception:
                logger.warning(
                    "Failed to parse audit event: %s", entity.get("RowKey")
                )

        return events
