# AVIS Echo Agent — Reference Implementation
# Task: T035 (Phase 3 — US1)
#
# Extends base agent image with echo-specific code

FROM python:3.11-slim AS base

LABEL maintainer="AVIS Asia Platform Team"
LABEL description="AVIS Echo Agent — reference implementation for platform validation"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies
COPY src/agents/echo_agent/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy base agent code (shared dependency)
COPY src/agent_base/ ./agent_base/

# Copy echo agent code
COPY src/agents/echo_agent/ ./agents/echo_agent/

# Expose port for health probes
EXPOSE 8081

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import httpx; r = httpx.get('http://localhost:8081/health'); r.raise_for_status()" || exit 1

# Run echo agent
CMD ["python", "-m", "agents.echo_agent.echo_agent"]
