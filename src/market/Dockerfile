# ----------  Build context = repo root  ----------
# Build: docker build -t market-agent -f src/market/Dockerfile .

FROM python:3.11-slim AS base

# Prevent Python from writing .pyc and enable unbuffered logs
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# --- Dependencies layer (cached) ---
FROM base AS deps

COPY src/shared/pyproject.toml  src/shared/
COPY src/shared/avis_shared/    src/shared/avis_shared/
COPY src/market/pyproject.toml  src/market/

# Install shared lib first, then market agent
RUN pip install --no-cache-dir src/shared/ \
 && pip install --no-cache-dir src/market/

# --- Runtime layer ---
FROM base AS runtime

# Non-root user
RUN groupadd --gid 1000 appuser \
 && useradd --uid 1000 --gid appuser --create-home appuser

# Copy installed packages from deps stage
COPY --from=deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=deps /usr/local/bin /usr/local/bin

# Copy application code
COPY src/market/market_agent/ /app/market_agent/

USER appuser

EXPOSE 8000

CMD ["uvicorn", "market_agent.app:app", "--host", "0.0.0.0", "--port", "8000"]
