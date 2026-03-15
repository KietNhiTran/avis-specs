"""AVIS Agent Registry — API routers."""

from registry.routers.agents import router as agents_router
from registry.routers.health import router as health_router
from registry.routers.well_known import router as well_known_router

__all__ = [
    "agents_router",
    "health_router",
    "well_known_router",
]
