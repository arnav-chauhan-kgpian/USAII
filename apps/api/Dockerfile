# =============================================================================
# Sentinel — API (FastAPI + deterministic eligibility engine)
# Build context MUST be the repo root (dockerContext: . in render.yaml) so that
# packages/ai is available — the API imports it via bootstrap.py.
# =============================================================================
FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

# ---- dependencies ----------------------------------------------------------
COPY apps/api/requirements.txt ./apps/api/requirements.txt
RUN pip install --upgrade pip && pip install -r apps/api/requirements.txt

# ---- source (api + the AI engine package) ----------------------------------
COPY apps/api ./apps/api
COPY packages/ai ./packages/ai

# Non-root
RUN useradd -m -u 1001 sentinel && chown -R sentinel:sentinel /app
USER sentinel

WORKDIR /app/apps/api/src
EXPOSE 8000

# Bind to Render's injected $PORT (defaults to 8000 locally). WEB_CONCURRENCY=1
# keeps memory under the free-tier 512MB limit (langchain/langgraph are heavy).
CMD ["sh", "-c", "gunicorn main:app \
     --worker-class uvicorn.workers.UvicornWorker \
     --workers ${WEB_CONCURRENCY:-1} \
     --bind 0.0.0.0:${PORT:-8000} \
     --timeout 120 \
     --access-logfile - \
     --error-logfile -"]
