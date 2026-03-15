"""Structured logging middleware with correlation ID extraction.

Task: T043 (Phase 5 — US3)

Extracts ``X-Correlation-Id`` from request headers, logs request/response
details with structured fields, and propagates W3C ``traceparent`` for
cross-agent tracing.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = logging.getLogger(__name__)


class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for structured request/response logging.

    Injects a correlation ID into the request state and logs:
    - Request method, path, and client IP
    - Response status code and processing duration
    - W3C traceparent header (if present)
    """

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        """Process request with structured logging."""
        # Extract or generate correlation ID
        correlation_id = request.headers.get(
            "X-Correlation-Id",
            str(uuid.uuid4()),
        )
        request.state.correlation_id = correlation_id

        # Extract W3C traceparent for distributed tracing
        traceparent = request.headers.get("traceparent", "")

        start_time = time.monotonic()

        logger.info(
            "Request: method=%s path=%s client=%s correlation_id=%s "
            "traceparent=%s",
            request.method,
            request.url.path,
            request.client.host if request.client else "unknown",
            correlation_id,
            traceparent or "none",
        )

        response = await call_next(request)

        duration_ms = (time.monotonic() - start_time) * 1000

        # Inject correlation ID into response headers
        response.headers["X-Correlation-Id"] = correlation_id

        logger.info(
            "Response: method=%s path=%s status=%d duration_ms=%.1f "
            "correlation_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            correlation_id,
        )

        return response
