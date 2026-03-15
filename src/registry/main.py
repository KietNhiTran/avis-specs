"""FastAPI application entry point for the AVIS Agent Registry.

Task: T032 (Phase 3 — US1)

Configures CORS middleware, X-Correlation-Id header injection,
global exception handlers mapping to ProblemDetails format, and
router includes for agents, well_known, and health.
"""

from __future__ import annotations

import logging
import os
import uuid
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from registry.models.api import ProblemDetails, ValidationProblemDetails
from registry.routers import agents, health, well_known
from registry.services.card_resolver import A2ACardResolver
from registry.services.table_storage import TableStorageClient
from registry.services.registry_service import RegistryService

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan: initialise and tear down services."""
    logger.info("Starting AVIS Agent Registry")

    # Initialise Table Storage client
    table_endpoint = os.getenv(
        "AZURE_TABLE_STORAGE_ENDPOINT",
        "https://avistablestorage.table.core.windows.net",
    )
    table_storage = TableStorageClient(endpoint=table_endpoint)

    # Initialise A2A Card Resolver
    card_resolver = A2ACardResolver(table_storage=table_storage)

    # Initialise Registry Service
    registry_service = RegistryService(
        table_storage=table_storage,
        card_resolver=card_resolver,
    )

    # Attach to app state for dependency injection
    app.state.table_storage = table_storage
    app.state.card_resolver = card_resolver
    app.state.registry_service = registry_service

    yield

    # Cleanup
    await table_storage.close()
    logger.info("AVIS Agent Registry shut down")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="AVIS Agent Registry",
        description=(
            "Central registry for the AVIS platform.  Manages agent "
            "registration, discovery, lifecycle, and health monitoring."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    # ── CORS Middleware ────────────────────────────────────────────────
    allowed_origins = os.getenv("CORS_ALLOWED_ORIGINS", "*").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Correlation ID Middleware ──────────────────────────────────────

    @app.middleware("http")
    async def correlation_id_middleware(
        request: Request,
        call_next: object,
    ) -> Response:
        """Inject X-Correlation-Id header if not present."""
        correlation_id = request.headers.get(
            "X-Correlation-Id",
            str(uuid.uuid4()),
        )
        request.state.correlation_id = correlation_id
        response: Response = await call_next(request)  # type: ignore[misc]
        response.headers["X-Correlation-Id"] = correlation_id
        return response

    # ── Exception Handlers ────────────────────────────────────────────

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """Map FastAPI validation errors to RFC 7807 ProblemDetails."""
        errors: dict[str, list[str]] = {}
        for error in exc.errors():
            loc = ".".join(str(l) for l in error["loc"])
            errors.setdefault(loc, []).append(error["msg"])

        detail = ValidationProblemDetails(
            type="https://avis.asia/problems/validation-error",
            title="Validation Error",
            status=422,
            detail="One or more request fields failed validation.",
            correlationId=getattr(request.state, "correlation_id", None),
            errors=errors,
        )
        return JSONResponse(
            status_code=422,
            content=detail.model_dump(by_alias=True, exclude_none=True),
        )

    @app.exception_handler(ValidationError)
    async def pydantic_validation_handler(
        request: Request,
        exc: ValidationError,
    ) -> JSONResponse:
        """Map Pydantic validation errors to RFC 7807 ProblemDetails."""
        errors: dict[str, list[str]] = {}
        for error in exc.errors():
            loc = ".".join(str(l) for l in error["loc"])
            errors.setdefault(loc, []).append(error["msg"])

        detail = ValidationProblemDetails(
            type="https://avis.asia/problems/validation-error",
            title="Validation Error",
            status=422,
            detail="Model validation failed.",
            errors=errors,
        )
        return JSONResponse(
            status_code=422,
            content=detail.model_dump(by_alias=True, exclude_none=True),
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        """Map unhandled exceptions to RFC 7807 ProblemDetails."""
        logger.exception("Unhandled exception: %s", exc)
        detail = ProblemDetails(
            type="https://avis.asia/problems/internal-error",
            title="Internal Server Error",
            status=500,
            detail="An unexpected error occurred.",
            correlationId=getattr(request.state, "correlation_id", None),
        )
        return JSONResponse(
            status_code=500,
            content=detail.model_dump(by_alias=True, exclude_none=True),
        )

    # ── Routers ───────────────────────────────────────────────────────
    app.include_router(agents.router)
    app.include_router(well_known.router)
    app.include_router(health.router)

    return app


app = create_app()
