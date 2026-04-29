"""Entra ID JWT validation for the Operations Dashboard.

Tokens are validated by checking issuer, audience, and signature
against the Entra ID OIDC discovery endpoint. In production, APIM
validates the JWT before the request reaches the dashboard; this
middleware provides defence-in-depth.
"""
from __future__ import annotations

import logging
from typing import Any

import httpx
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from dashboard_app.config import Settings, get_settings

logger = logging.getLogger(__name__)

_bearer = HTTPBearer(auto_error=False)

# Cached JWKS keys
_jwks_cache: dict[str, Any] = {}


async def _get_jwks(tenant_id: str) -> dict[str, Any]:
    """Fetch and cache the Entra ID JWKS keys."""
    if _jwks_cache.get("keys"):
        return _jwks_cache

    url = f"https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, timeout=10)
        resp.raise_for_status()
        _jwks_cache.update(resp.json())
    return _jwks_cache


async def validate_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Validate the Entra ID JWT from the Authorization header.

    Returns the decoded token claims on success.
    Raises HTTP 401 if token is missing/invalid.
    """
    # Skip auth if Entra ID is not configured (local dev)
    if not settings.entra_tenant_id or not settings.entra_client_id:
        return {"sub": "local-dev", "name": "Local Developer"}

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization token",
        )

    token = credentials.credentials
    try:
        from jose import jwt as jose_jwt

        jwks = await _get_jwks(settings.entra_tenant_id)
        # Decode header to find the signing key
        unverified_header = jose_jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")

        rsa_key: dict[str, Any] = {}
        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                rsa_key = key
                break

        if not rsa_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unable to find signing key",
            )

        payload = jose_jwt.decode(
            token,
            rsa_key,
            algorithms=["RS256"],
            audience=settings.entra_client_id,
            issuer=f"https://login.microsoftonline.com/{settings.entra_tenant_id}/v2.0",
        )
        return payload
    except HTTPException:
        raise
    except Exception:
        logger.warning("JWT validation failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
