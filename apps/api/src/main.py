"""
Sentinel — FastAPI Application Entry Point.

Wires the real eligibility engine (packages/ai) to an HTTP API with auth, RBAC,
rate limiting, CORS, structured logs, Sentry, and Prometheus metrics. SQLite by
default; Postgres on Render via DATABASE_URL. Observability/rate-limit libraries
are imported optionally so the app also boots in a minimal local environment.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import bootstrap  # noqa: F401  — must come first; makes packages/ai importable
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse

from db import init_db
from settings import settings
from routers import auth, audit, citizens, eligibility, programs, reviews

# ─── Structured logging ──────────────────────────────────────────────────────
try:
    import structlog

    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ]
    )
    log = structlog.get_logger("sentinel.api")
except Exception:  # pragma: no cover
    logging.basicConfig(level=logging.INFO)
    log = logging.getLogger("sentinel.api")

# ─── Sentry (optional) ───────────────────────────────────────────────────────
if settings.sentry_dsn:
    try:
        import sentry_sdk

        sentry_sdk.init(
            dsn=settings.sentry_dsn,
            environment=settings.environment,
            traces_sample_rate=0.1,
        )
    except Exception:  # pragma: no cover
        pass

# ─── Prometheus (optional) ───────────────────────────────────────────────────
try:
    from prometheus_client import Counter, Histogram, CONTENT_TYPE_LATEST, generate_latest

    REQUESTS = Counter("sentinel_http_requests_total", "HTTP requests", ["method", "path", "status"])
    LATENCY = Histogram("sentinel_http_request_seconds", "HTTP latency", ["method", "path"])
    _PROM = True
except Exception:  # pragma: no cover
    _PROM = False

# ─── Rate limiting (optional) ────────────────────────────────────────────────
try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
    from slowapi.util import get_remote_address

    limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit_default])
    _RATELIMIT = True
except Exception:  # pragma: no cover
    limiter = None
    _RATELIMIT = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail closed: never run production with the default JWT secret.
    if settings.is_production and settings.jwt_secret_key == "dev-insecure-change-me-in-production":
        raise RuntimeError("JWT_SECRET_KEY must be set in production")
    # Don't let a transient DB hiccup at boot crash the whole service (Render may
    # start the API before Postgres is ready). The service comes up and /health
    # stays green; tables are ensured here and lazily on first request if needed.
    try:
        await init_db()
        app.state.db_ready = True
    except Exception as exc:  # pragma: no cover
        app.state.db_ready = False
        log.error(f"init_db failed at startup (will retry on first request): {exc}")
    log.info(
        f"startup env={settings.environment} llm={settings.llm_active} "
        f"db={settings.database_url.split(':')[0]}"
    )
    yield


app = FastAPI(
    title=settings.app_name,
    description="The First Benefits AI That Knows When Not To Decide.",
    version="1.0.0",
    lifespan=lifespan,
)

if _RATELIMIT:
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    import time

    start = time.monotonic()
    response = await call_next(request)
    if _PROM:
        path = request.url.path
        REQUESTS.labels(request.method, path, response.status_code).inc()
        LATENCY.labels(request.method, path).observe(time.monotonic() - start)
    return response


API = f"/api/{settings.api_version}"

app.include_router(auth.router, prefix=f"{API}/auth", tags=["Authentication"])
app.include_router(citizens.router, prefix=f"{API}/citizens", tags=["Citizens"])
app.include_router(programs.router, prefix=f"{API}/programs", tags=["Programs"])
app.include_router(eligibility.router, prefix=f"{API}/eligibility", tags=["Eligibility"])
app.include_router(audit.router, prefix=f"{API}/audit", tags=["Audit"])
app.include_router(reviews.router, prefix=f"{API}/reviews", tags=["Human Review"])


@app.get("/health", tags=["System"])
async def health_check() -> dict:
    return {
        "status": "healthy",
        "service": "sentinel-api",
        "version": "1.0.0",
        "engine": "live",
        "llm_active": settings.llm_active,
        "llm_provider": settings.llm_provider,
        "database": settings.database_url.split(":")[0],
        "environment": settings.environment,
    }


@app.get("/metrics", tags=["System"])
async def metrics():
    if not _PROM:
        return JSONResponse({"error": "prometheus_client not installed"}, status_code=501)
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/", tags=["System"])
async def root() -> dict:
    return {"service": settings.app_name, "tagline": "The First Benefits AI That Knows When Not To Decide.", "docs": "/docs"}
