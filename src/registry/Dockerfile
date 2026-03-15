# AVIS Agent Registry — FastAPI API
# Task: T033 (Phase 3 — US1)
#
# Python 3.11 slim image, FastAPI + uvicorn, exposes port 8080

FROM python:3.11-slim AS base

LABEL maintainer="AVIS Asia Platform Team"
LABEL description="AVIS Agent Registry API — agent registration, discovery, and lifecycle management"

# Prevent Python from writing .pyc and enable unbuffered output
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first for layer caching
COPY src/registry/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy registry source code
COPY src/registry/ ./registry/

# Expose port (ACA default)
EXPOSE 8080

# Health check — polled by ACA
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import httpx; r = httpx.get('http://localhost:8080/health'); r.raise_for_status()" || exit 1

# Run with uvicorn
CMD ["uvicorn", "registry.main:app", "--host", "0.0.0.0", "--port", "8080", "--log-level", "info"]
