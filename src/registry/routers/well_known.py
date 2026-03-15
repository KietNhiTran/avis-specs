"""Registry well-known Agent Card endpoint.

Task: T030 (Phase 3 — US1)

Serves the registry's own A2A v1.0 Agent Card at
``GET /.well-known/agent-card.json`` with discovery and health-check
skills.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter

logger = logging.getLogger(__name__)

router = APIRouter(tags=["well-known"])

_REGISTRY_CARD: dict[str, Any] = {
    "protocolVersion": "1.0",
    "id": "avis-registry",
    "name": "AVIS Agent Registry",
    "version": "0.1.0",
    "description": (
        "Central registry for the AVIS platform.  Manages agent "
        "registration, discovery, lifecycle, and health monitoring."
    ),
    "homepage": "https://github.com/KietNhiTran/avis-specs",
    "supportedInterfaces": [
        {
            "protocol": "https",
            "url": "/v1/registry",
            "mediaType": "application/json",
        },
    ],
    "skills": [
        {
            "id": "agent-registration",
            "name": "Agent Registration",
            "description": "Register, update, and deregister agents.",
            "tags": ["registry", "management"],
        },
        {
            "id": "agent-discovery",
            "name": "Agent Discovery",
            "description": "Discover registered agents by status, tags, or skills.",
            "tags": ["registry", "discovery"],
        },
        {
            "id": "health-check",
            "name": "Platform Health",
            "description": "Check overall platform health and component status.",
            "tags": ["health", "monitoring"],
        },
    ],
    "capabilities": {
        "pushNotifications": False,
        "streaming": False,
        "stateTransitionHistory": False,
    },
    "securitySchemes": {
        "entraId": {
            "type": "oauth2",
            "description": "Azure Entra ID Bearer token",
            "flows": {
                "clientCredentials": {
                    "tokenUrl": (
                        "https://login.microsoftonline.com/"
                        "{tenantId}/oauth2/v2.0/token"
                    ),
                    "scopes": {},
                },
            },
        },
    },
    "security": [{"entraId": []}],
}


@router.get("/.well-known/agent-card.json")
async def get_well_known_card() -> dict[str, Any]:
    """Serve the registry's own A2A v1.0 Agent Card."""
    return _REGISTRY_CARD
