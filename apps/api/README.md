# API — FastAPI backend

Python 3.12 · FastAPI · async · Pydantic v2 · PostgreSQL + pgvector

## Quick start

```bash
# From the repo root
cd apps/api
uv sync --all-extras    # or: pip install -e ".[dev]"

# Run dev server (auto-reload)
uv run uvicorn src.main:app --reload --port 8000

# Open docs
open http://localhost:8000/docs
```

For full-stack dev including frontend, prefer the root command:
```bash
pnpm dev    # starts api + web together via Turbo
```

## What's here

```
apps/api/
├── Dockerfile           # multi-stage prod build
├── pyproject.toml       # deps + ruff + pytest config
└── src/
    ├── main.py          # FastAPI app + router wiring
    ├── config.py        # pydantic-settings
    ├── db/              # SQLAlchemy async session + models (skeleton)
    └── routers/         # auth, citizens, conversations, eligibility,
                         # applications, documents, reviews, benefits
```

The agents, knowledge graph, eligibility engine, application copilot,
and review system live in [`packages/ai/`](../../packages/ai/) — the API layer
imports them as a library.

## Architecture

```
HTTP request
    ↓
FastAPI router
    ↓
Service layer
    ↓
packages/ai/* (orchestrator, engines, queue, etc.)
    ↓
PostgreSQL + Redis + Supabase Storage
```

## Endpoints (high level)

| Prefix | Module | Source |
|---|---|---|
| `/api/v1/auth/*` | JWT login / register / refresh | `routers/auth.py` |
| `/api/v1/citizens/*` | Profile CRUD | `routers/citizens.py` |
| `/api/v1/conversations/*` | AI chat — SSE streaming | `routers/conversations.py` |
| `/api/v1/eligibility/*` | Eligibility check / explain | `routers/eligibility.py` |
| `/api/v1/applications/*` | Application drafts + submit | `routers/applications.py` |
| `/api/v1/documents/*` | Document upload + OCR | `routers/documents.py` |
| `/api/v1/reviews/*` | Reviewer dashboard | `routers/reviews.py` |
| `/api/v1/benefits/*` | Benefits catalog | `routers/benefits.py` |
| `/review/*` | Human-review API (mounted from `packages/ai/src/review/api/`) | `review/api/router.py` |
| `/health` | Liveness probe | `main.py` |

→ Full schemas in [`docs/api-contracts.md`](../../docs/api-contracts.md).

## Environment

The API reads from `.env.local` at the repo root. See [`../../.env.example`](../../.env.example) for the full reference. The minimal set to run:

```bash
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/sentinel
REDIS_URL=redis://localhost:6379/0
OPENAI_API_KEY=sk-...
JWT_SECRET_KEY=$(openssl rand -hex 32)
```

## Database setup

```bash
# From the repo root
pnpm infra:up           # spins up postgres + redis via docker-compose
pnpm db:migrate         # applies init.sql + seed.sql + knowledge/sql/schema.sql
```

The schema includes pgvector + pg_trgm extensions, knowledge graph tables,
audit logs with append-only rules, and the hybrid search SQL function.

## Testing

```bash
cd packages/ai
uv run pytest                    # all tests
uv run pytest tests/test_eligibility.py -v
uv run pytest tests/ --cov=src --cov-report=html
```

## Production deployment

The included Dockerfile is production-grade:
- Multi-stage build
- Non-root `appuser`
- Healthcheck on `/health`
- 4 uvicorn workers + uvloop + httptools

See [`docs/deployment.md`](../../docs/deployment.md) for full deployment notes (Fly.io / Railway / Render).
