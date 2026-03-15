# ──────────────────────────────────────────────────────────────────────────────
# AVIS Base Agent — Container Image
# Task: T021 (Phase 2)
#
# Python 3.11 slim base with agent-framework-a2a, Azure SDKs, and health check.
# All AVIS domain agents extend this image via multi-stage build.
# ──────────────────────────────────────────────────────────────────────────────

FROM python:3.11-slim AS base

# Metadata
LABEL maintainer="AVIS Platform Team"
LABEL description="AVIS Base Agent — shared container image for all AVIS agents"

# Environment
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Create non-root user
RUN groupadd --gid 1000 avis && \
    useradd --uid 1000 --gid 1000 --create-home avis

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy base agent source
COPY . .

# Health check — polled by ACA at configurable interval (default 30s)
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')" || exit 1

# Run as non-root user
USER avis

# Default port
EXPOSE 8080

# Entry point (overridden by domain agents)
CMD ["python", "-m", "agent_base"]
