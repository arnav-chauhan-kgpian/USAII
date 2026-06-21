# Deployment Guide

Sentinel is designed to deploy on standard cloud infrastructure. Below are the recommended targets and the configuration each one needs.

## Architecture for production

```
┌─────────────────┐          ┌────────────────┐
│  Vercel         │ ◀───────▶│  Fly.io /      │
│  Next.js 15     │          │  Railway       │
│  Frontend       │          │  FastAPI       │
└─────────────────┘          └────────┬───────┘
                                       │
                       ┌───────────────┼───────────────┐
                       │               │               │
                ┌──────▼──────┐ ┌─────▼─────┐ ┌──────▼──────┐
                │  Supabase / │ │  Upstash  │ │  Supabase   │
                │  Neon       │ │  Redis    │ │  Storage    │
                │  Postgres   │ │           │ │  (docs)     │
                │  + pgvector │ │           │ │             │
                └─────────────┘ └───────────┘ └─────────────┘
                       │
                       ▼
                ┌─────────────┐
                │  OpenAI     │
                │  GPT-4.1    │
                │  +          │
                │  embeddings │
                └─────────────┘
```

## Frontend → Vercel

```bash
# From the repo root
vercel link
vercel env pull .env.local

# Required env vars in Vercel:
#   NEXT_PUBLIC_API_URL
#   NEXTAUTH_URL
#   NEXTAUTH_SECRET

# Then:
vercel deploy --prod
```

The Next.js 15 app uses the App Router and SSR — Vercel auto-detects the framework. Build command: `pnpm build`. Output directory: `.next`.

## API → Fly.io

```bash
# One-time
fly auth login
fly launch --no-deploy           # creates fly.toml

# Configure secrets
fly secrets set \
  OPENAI_API_KEY=sk-... \
  DATABASE_URL=postgres://... \
  REDIS_URL=redis://... \
  JWT_SECRET_KEY=$(openssl rand -hex 32) \
  SUPABASE_URL=https://....supabase.co \
  SUPABASE_SERVICE_ROLE_KEY=eyJ...

# Deploy
fly deploy --config apps/api/fly.toml
```

The included `apps/api/Dockerfile` is the production target — multi-stage build, non-root user, healthcheck, 4 uvicorn workers with `uvloop` + `httptools`.

Recommended Fly.io VM size: `shared-cpu-1x` with 1GB RAM for low traffic, scale up to `performance-2x` 4GB for production.

## Database → Supabase or Neon

Either works. Both support `pgvector` natively.

```bash
# Apply schema
psql $DATABASE_URL < infra/postgres/init.sql
psql $DATABASE_URL < infra/postgres/seed.sql
psql $DATABASE_URL < packages/ai/src/knowledge/sql/schema.sql

# Verify pgvector extension is enabled
psql $DATABASE_URL -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### Indexes for production

The IVFFlat indexes in `schema.sql` work for up to ~10K embeddings. For larger datasets, switch to HNSW:

```sql
DROP INDEX IF EXISTS kg_embeddings_vec_idx;
CREATE INDEX kg_embeddings_hnsw_idx ON kg_embeddings
    USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);
```

## Redis → Upstash

```bash
# Get connection string from Upstash dashboard
REDIS_URL=rediss://default:...@us1-careful-koala-12345.upstash.io:6379

# Set on the API
fly secrets set REDIS_URL=$REDIS_URL --app sentinel-api
```

## Document storage → Supabase Storage

1. Create a bucket called `benefit-documents` (private)
2. RLS: only authenticated users can upload to `{citizen_id}/*`
3. Set lifecycle: documents auto-delete 7 years after upload (matches federal record-keeping requirements)

```sql
-- RLS policy
CREATE POLICY "Citizens can upload their own documents"
ON storage.objects FOR INSERT
TO authenticated
WITH CHECK (bucket_id = 'benefit-documents' AND auth.uid()::text = (storage.foldername(name))[1]);
```

## LangGraph checkpointer

For production, switch from `MemorySaver` to `AsyncPostgresSaver`:

```bash
# Set env var
LANGGRAPH_CHECKPOINT_BACKEND=postgres
```

This is handled automatically in [`packages/ai/src/memory/checkpointer.py`](../packages/ai/src/memory/checkpointer.py). Conversation state will persist across API restarts, enabling resume.

## Environment variables

See [`.env.example`](../.env.example) for the complete reference. Production must have:

| Variable | Why it matters |
|---|---|
| `JWT_SECRET_KEY` | Generate fresh: `openssl rand -hex 32`. Don't reuse across environments. |
| `OPENAI_API_KEY` | Required for all LLM + embedding calls. |
| `DATABASE_URL` | Production Postgres with pgvector. |
| `REDIS_URL` | For session cache + Celery broker. |
| `SUPABASE_SERVICE_ROLE_KEY` | For server-side document operations. |
| `LANGCHAIN_TRACING_V2=true` | Strongly recommended — enables LangSmith observability. |
| `AUDIT_LOG_SENSITIVE_MASK=true` | Masks PII in logs (don't disable in production). |

## Health checks

- Frontend: `GET /` (Vercel handles)
- API: `GET /health` returns `{"status": "healthy"}` (already implemented)
- DB: monitor via your provider's dashboard
- Redis: monitor via Upstash dashboard

## Observability

The API ships with structured logging via `structlog` and OpenTelemetry SDK preconfigured (see `apps/api/pyproject.toml`). Recommended integrations:

| Tool | Purpose |
|---|---|
| **LangSmith** | LLM tracing across all 6 agents (free tier sufficient for hackathon scale) |
| **Sentry** | Frontend error tracking |
| **Datadog / New Relic / Honeycomb** | Backend APM |
| **PostHog** | Privacy-respecting product analytics |

## Cost estimate (for context)

For 1,000 monthly active citizens, expected costs:

| Service | Monthly cost |
|---|---|
| Vercel Pro | $20 |
| Fly.io API (performance-2x) | $30 |
| Supabase (Pro plan) | $25 |
| Upstash Redis | $0 (free tier sufficient) |
| OpenAI API (GPT-4.1 + embeddings) | ~$200–400 (varies with conversation depth) |
| **Total** | **~$275–475** |

At 10K monthly active, the OpenAI cost dominates and the architecture supports caching + cheaper-model routing for non-critical inference paths.

## Security posture

- **All secrets in environment variables** — no committed credentials
- **JWT with rotation** — refresh tokens 7-day lifetime
- **CORS allowlist** — `.env.example` documents `CORS_ALLOWED_ORIGINS`
- **Rate limiting** — middleware in `apps/api/src/main.py`
- **HTTPS-only** — both Vercel and Fly.io enforce this
- **Audit log integrity** — SHA-256 checksums on every record
- **Append-only audit DB** — `CREATE RULE` enforces immutability
- **Document encryption** — Supabase Storage encrypts at rest + in transit

## Disaster recovery

- **DB backups**: Supabase/Neon both include daily automated backups. Enable point-in-time recovery for production.
- **Audit log recovery**: audit records include SHA-256 checksums — corrupted records are detectable on restore.
- **Conversation resume**: LangGraph checkpoints in Postgres mean dropped sessions can resume.

## Compliance considerations

This system handles PII for low-income individuals. Before processing real citizen data:
- Add a documented BAA with the LLM provider (OpenAI offers one)
- Configure data residency (some states require in-state data centers)
- Enable encryption-at-rest on the document storage bucket
- Implement breach notification per state law (timeframes vary)

The architecture supports all of these; they aren't shipped because this is a hackathon demonstration.
