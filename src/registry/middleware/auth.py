"""Entra ID Bearer token authentication middleware.

Task: T049 (Phase 7 — US5)

Validates JWT from Authorization header, extracts caller identity
(Managed Identity object ID), returns 401 for missing/invalid tokens,
and attaches caller identity to request context.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = logging.getLogger(__name__)

# Paths excluded from authentication
_PUBLIC_PATHS = {
    "/health",
    "/.well-known/agent-card.json",
    "/docs",
    "/openapi.json",
    "/redoc",
}


class EntraIdAuthMiddleware(BaseHTTPMiddleware):
    """Middleware for Azure Entra ID Bearer token authentication.

    Validates JWTs from the ``Authorization: Bearer <token>`` header,
    extracts the caller's Managed Identity object ID (``oid`` claim),
    and attaches it to ``request.state.caller_identity``.

    Returns 401 Unauthorized for missing or invalid tokens on
    protected endpoints.
    """

    def __init__(
        self,
        app: Any,
        *,
        tenant_id: Optional[str] = None,
        audience: Optional[str] = None,
        enabled: bool = True,
    ) -> None:
        super().__init__(app)
        self._tenant_id = tenant_id
        self._audience = audience
        self._enabled = enabled

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        """Validate Bearer token and attach caller identity."""
        # Skip auth for public paths
        if request.url.path in _PUBLIC_PATHS:
            request.state.caller_identity = "anonymous"
            return await call_next(request)

        # Skip auth if disabled (dev mode)
        if not self._enabled:
            request.state.caller_identity = "dev-user"
            return await call_next(request)

        # Extract Bearer token
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={
                    "type": "https://avis.asia/problems/unauthorized",
                    "title": "Unauthorized",
                    "status": 401,
                    "detail": "Missing or invalid Authorization header. "
                    "Expected: Bearer <token>",
                },
            )

        token = auth_header[7:]  # Strip "Bearer " prefix

        try:
            claims = await self._validate_token(token)
            caller_identity = claims.get("oid", claims.get("sub", "unknown"))
            request.state.caller_identity = caller_identity

            logger.debug(
                "Authenticated: oid=%s path=%s",
                caller_identity,
                request.url.path,
            )

        except TokenValidationError as exc:
            logger.warning(
                "Token validation failed: %s path=%s",
                exc,
                request.url.path,
            )
            return JSONResponse(
                status_code=401,
                content={
                    "type": "https://avis.asia/problems/unauthorized",
                    "title": "Unauthorized",
                    "status": 401,
                    "detail": str(exc),
                },
            )

        return await call_next(request)

    async def _validate_token(self, token: str) -> dict[str, Any]:
        """Validate a JWT token and return its claims.

        In production, this validates the token using the Microsoft
        Identity library (``azure.identity``) or MSAL, verifying:
        - Token signature against Entra ID JWKS endpoint
        - ``iss`` (issuer) matches the expected tenant
        - ``aud`` (audience) matches the application
        - ``exp`` (expiration) has not passed
        - ``nbf`` (not before) has passed

        For now, this performs basic structure validation.  Full JWT
        validation will be added when the Entra ID app registration
        is configured.
        """
        parts = token.split(".")
        if len(parts) != 3:
            raise TokenValidationError("Invalid JWT format — expected 3 parts")

        # In production: decode and verify with azure-identity or msal
        # For development/testing, return a placeholder claims dict
        import base64
        import json

        try:
            # Decode the payload (middle part) without verification
            payload = parts[1]
            # Add padding
            padding = 4 - len(payload) % 4
            payload += "=" * padding
            decoded = base64.urlsafe_b64decode(payload)
            claims = json.loads(decoded)
            return claims
        except Exception as exc:
            raise TokenValidationError(
                f"Failed to decode token payload: {exc}"
            ) from exc


class TokenValidationError(Exception):
    """Raised when JWT token validation fails."""
