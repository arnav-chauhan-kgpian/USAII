# =============================================================================
# Sentinel — Worker (arq + LangGraph + OCR)
# Build context MUST be the repo root (dockerContext: . in render.yaml).
# Reuses the API's requirements (same engine + deps) and the AI package.
# =============================================================================
FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY apps/api/requirements.txt ./apps/api/requirements.txt
RUN pip install --upgrade pip && pip install -r apps/api/requirements.txt

COPY apps/api ./apps/api
COPY packages/ai ./packages/ai
COPY worker ./worker

RUN useradd -m -u 1001 sentinel && chown -R sentinel:sentinel /app
USER sentinel

WORKDIR /app
CMD ["arq", "worker.worker.WorkerSettings"]
