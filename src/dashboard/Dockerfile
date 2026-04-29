# ----------  Build context = repo root  ----------
# Build: docker build -t avis-dashboard -f src/dashboard/Dockerfile .

# --- Frontend build stage (Node) ---
FROM node:22-slim AS frontend

WORKDIR /frontend
COPY src/dashboard/frontend/package.json src/dashboard/frontend/package-lock.json* ./
RUN npm ci --ignore-scripts
COPY src/dashboard/frontend/ ./
RUN npx vite build

# --- Python base ---
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# --- Dependencies layer (cached) ---
FROM base AS deps

COPY src/shared/pyproject.toml  src/shared/
COPY src/shared/avis_shared/    src/shared/avis_shared/
COPY src/dashboard/pyproject.toml  src/dashboard/

RUN pip install --no-cache-dir src/shared/ \
 && pip install --no-cache-dir src/dashboard/

# --- Runtime layer ---
FROM base AS runtime

# Non-root user
RUN groupadd --gid 1000 appuser \
 && useradd --uid 1000 --gid appuser --create-home appuser

# Copy installed packages from deps stage
COPY --from=deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=deps /usr/local/bin /usr/local/bin

# Copy application code
COPY src/dashboard/dashboard_app/ /app/dashboard_app/

# Copy frontend build output (Vite outputs to ../dashboard_app/static/ relative to frontend/)
COPY --from=frontend /dashboard_app/static/ /app/dashboard_app/static/

USER appuser

EXPOSE 8000

CMD ["uvicorn", "dashboard_app.app:app", "--host", "0.0.0.0", "--port", "8000"]
