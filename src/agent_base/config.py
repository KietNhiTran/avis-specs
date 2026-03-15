"""App Configuration client with hierarchical label resolution.

Task: T046 (Phase 6 — US4)

Provides:
- Hierarchical config resolution (village > region > system fallback)
- Dynamic refresh polling with configurable interval (< 60s for SC-005)
- Type-safe value parsing
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from azure.appconfiguration.aio import AzureAppConfigurationClient
from azure.identity.aio import DefaultAzureCredential

logger = logging.getLogger(__name__)

_DEFAULT_REFRESH_INTERVAL = 30  # seconds (< 60s for SC-005)


class AppConfigClient:
    """Hierarchical App Configuration client for AVIS agents.

    Resolves configuration values using a label priority chain:
    ``village:{village-id}`` > ``region:{region-id}`` > ``system``

    Supports dynamic refresh polling so agents pick up config changes
    within 60 seconds without restart (SC-005).
    """

    def __init__(
        self,
        endpoint: str,
        *,
        credential: Optional[Any] = None,
        village_id: Optional[str] = None,
        region_id: Optional[str] = None,
        refresh_interval: int = _DEFAULT_REFRESH_INTERVAL,
        on_refresh: Optional[Callable[[str, Any, Any], None]] = None,
    ) -> None:
        """Initialise the App Configuration client.

        Parameters
        ----------
        endpoint:
            Azure App Configuration endpoint URL.
        credential:
            Azure credential for authentication.
        village_id:
            Village identifier for village-scoped resolution.
        region_id:
            Region identifier for region-scoped resolution.
        refresh_interval:
            Polling interval in seconds for config refresh.
        on_refresh:
            Callback invoked when a value changes: ``(key, old, new)``.
        """
        self._endpoint = endpoint
        self._credential = credential or DefaultAzureCredential()
        self._village_id = village_id
        self._region_id = region_id
        self._refresh_interval = refresh_interval
        self._on_refresh = on_refresh
        self._client: Optional[AzureAppConfigurationClient] = None
        self._cache: dict[str, Any] = {}
        self._refresh_task: Optional[asyncio.Task[None]] = None

    async def _get_client(self) -> AzureAppConfigurationClient:
        if self._client is None:
            self._client = AzureAppConfigurationClient(
                base_url=self._endpoint,
                credential=self._credential,
            )
        return self._client

    async def close(self) -> None:
        """Close the client and stop refresh polling."""
        if self._refresh_task and not self._refresh_task.done():
            self._refresh_task.cancel()
            try:
                await self._refresh_task
            except asyncio.CancelledError:
                pass
        if self._client:
            await self._client.close()
            self._client = None

    # ── Label Hierarchy ────────────────────────────────────────────────────

    def _get_label_chain(self) -> list[Optional[str]]:
        """Build the label resolution chain (most specific first).

        Priority: village:{village-id} > region:{region-id} > system
        """
        labels: list[Optional[str]] = []
        if self._village_id:
            labels.append(f"village:{self._village_id}")
        if self._region_id:
            labels.append(f"region:{self._region_id}")
        labels.append(None)  # system (no label)
        return labels

    # ── Read Operations ────────────────────────────────────────────────────

    async def get(
        self,
        key: str,
        *,
        default: Any = None,
    ) -> Any:
        """Get a configuration value with hierarchical resolution.

        Tries labels in priority order (village > region > system) and
        returns the first matching value.  Returns ``default`` if no
        match is found.
        """
        # Check cache first
        if key in self._cache:
            return self._cache[key]

        client = await self._get_client()

        for label in self._get_label_chain():
            try:
                setting = await client.get_configuration_setting(
                    key=key,
                    label=label,
                )
                if setting and setting.value is not None:
                    value = self._parse_value(setting.value, setting.content_type)
                    self._cache[key] = value
                    return value
            except Exception:
                continue

        return default

    async def get_int(self, key: str, *, default: int = 0) -> int:
        """Get a configuration value as an integer."""
        value = await self.get(key, default=default)
        return int(value) if value is not None else default

    async def get_float(self, key: str, *, default: float = 0.0) -> float:
        """Get a configuration value as a float."""
        value = await self.get(key, default=default)
        return float(value) if value is not None else default

    async def get_bool(self, key: str, *, default: bool = False) -> bool:
        """Get a configuration value as a boolean."""
        value = await self.get(key, default=default)
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.lower() in ("true", "1", "yes")
        return default

    async def get_json(self, key: str, *, default: Any = None) -> Any:
        """Get a configuration value as parsed JSON."""
        value = await self.get(key, default=None)
        if value is None:
            return default
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return default
        return value

    # ── Refresh Polling ────────────────────────────────────────────────────

    async def start_refresh(self) -> None:
        """Start background refresh polling."""
        logger.info(
            "Starting config refresh polling (interval=%ds)",
            self._refresh_interval,
        )
        self._refresh_task = asyncio.create_task(self._refresh_loop())

    async def _refresh_loop(self) -> None:
        """Periodically refresh cached configuration values."""
        while True:
            try:
                await asyncio.sleep(self._refresh_interval)
                await self._refresh_cache()
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Config refresh failed")

    async def _refresh_cache(self) -> None:
        """Re-read all cached keys and detect changes."""
        client = await self._get_client()
        updated_keys: list[str] = []

        for key in list(self._cache.keys()):
            old_value = self._cache[key]
            new_value = None

            for label in self._get_label_chain():
                try:
                    setting = await client.get_configuration_setting(
                        key=key,
                        label=label,
                    )
                    if setting and setting.value is not None:
                        new_value = self._parse_value(
                            setting.value, setting.content_type
                        )
                        break
                except Exception:
                    continue

            if new_value is not None and new_value != old_value:
                self._cache[key] = new_value
                updated_keys.append(key)
                logger.info(
                    "Config changed: key=%s old=%s new=%s",
                    key,
                    old_value,
                    new_value,
                )
                if self._on_refresh:
                    self._on_refresh(key, old_value, new_value)

        if updated_keys:
            logger.info(
                "Config refresh: %d key(s) updated: %s",
                len(updated_keys),
                ", ".join(updated_keys),
            )

    # ── Value Parsing ──────────────────────────────────────────────────────

    @staticmethod
    def _parse_value(
        value: str,
        content_type: Optional[str] = None,
    ) -> Any:
        """Parse a configuration value based on content type."""
        if content_type and "json" in content_type:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        return value
