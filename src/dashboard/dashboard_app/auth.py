"""Entra ID authentication for the Operations Dashboard.

Supports two auth flows:
  1. EasyAuth (browser): Container Apps EasyAuth handles SSO login,
     sets X-MS-CLIENT-PRINCIPAL header with Base64-encoded user claims.
  2. Bearer JWT (API clients via APIM): Authorization header with JWT
     validated against Entra ID OIDC endpoint.
  3. Local dev: auth skipped when ENTRA_TENANT_ID is not configured.
"""
from __future__ import annotations

import base64
import json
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


def _parse_easyauth_principal(header_value: str) -> dict[str, Any] | None:
    """Decode the X-MS-CLIENT-PRINCIPAL header set by Container Apps EasyAuth.

    Returns a dict with user claims, or None if parsing fails.
    The header is Base64-encoded JSON with structure:
    {"auth_typ": "aad", "claims": [{"typ": "name", "val": "..."}, ...], ...}
    """
    try:
        decoded = base64.b64decode(header_value)
        principal = json.loads(decoded)
        # Flatten claims array into a dict for easy access
        claims: dict[str, Any] = {}
        for claim in principal.get("claims", []):
            typ = claim.get("typ", "")
            val = claim.get("val", "")
            # Map common claim types to friendly names
            if typ == "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/name":
                claims["name"] = val
            elif typ == "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress":
                claims["email"] = val
            elif typ == "http://schemas.microsoft.com/identity/claims/objectidentifier":
                claims["oid"] = val
            elif typ == "preferred_username":
                claims.setdefault("name", val)
            elif typ == "name":
                claims["name"] = val
            elif typ == "sub":
                claims["sub"] = val
        # Ensure we have at least a sub claim
        if "sub" not in claims:
            claims["sub"] = principal.get("name_typ", "easyauth-user")
        claims["_auth_method"] = "easyauth"
        return claims
    except Exception:
        logger.warning("Failed to parse X-MS-CLIENT-PRINCIPAL header", exc_info=True)
        return None


async def validate_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Validate user identity from EasyAuth headers or Bearer JWT.

    Priority:
      1. X-MS-CLIENT-PRINCIPAL header (EasyAuth — browser SSO flow)
      2. Authorization: Bearer <jwt> (APIM / programmatic API clients)
      3. Skip auth if Entra ID not configured (local dev)
    """
    # --- Priority 1: EasyAuth header (browser flow) ---
    easyauth_header = request.headers.get("x-ms-client-principal")
    if easyauth_header:
        claims = _parse_easyauth_principal(easyauth_header)
        if claims:
            return claims
        # Header present but invalid — don't fall through, reject
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid EasyAuth principal header",
        )

    # --- Priority 2: Bearer JWT (API client flow) ---
    if credentials is not None:
        token = credentials.credentials
        # Need Entra config for JWT validation
        if not settings.entra_tenant_id or not settings.entra_client_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="JWT validation not configured",
            )
        try:
            from jose import jwt as jose_jwt

            jwks = await _get_jwks(settings.entra_tenant_id)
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
            payload["_auth_method"] = "jwt"
            return payload
        except HTTPException:
            raise
        except Exception:
            logger.warning("JWT validation failed", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
            )

    # --- Priority 3: No auth configured (local dev) ---
    if not settings.entra_tenant_id or not settings.entra_client_id:
        return {"sub": "local-dev", "name": "Local Developer", "_auth_method": "none"}

    # Entra is configured but no credentials provided
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing authorization — sign in via browser or provide Bearer token",
    )
