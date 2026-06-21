# Backend — Run & Verify

A **real, running FastAPI backend** wired to the actual eligibility engine in
`packages/ai`. No Docker, no Postgres, no OpenAI key required — it runs on
SQLite and the deterministic rule engine out of the box.

## Run

```bash
# from repo root
pnpm api:dev
# or directly:
cd apps/api/src && python -m uvicorn main:app --reload --port 8000
```

- API:    http://localhost:8000
- Docs:   http://localhost:8000/docs  (interactive Swagger UI)
- Health: http://localhost:8000/health

The Next.js app already proxies `/api/v1/*` → `http://localhost:8000` (see
`apps/web/next.config.ts`), so the frontend can call the live backend.

## Test

```bash
pnpm api:test          # or: cd apps/api && python -m pytest -q
```

5 end-to-end tests cover health, the program catalog, Sarah's SNAP eligibility
(real engine verdict), audit SHA-256 integrity, and JWT-protected routes.

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET  | `/health` | Service + engine status |
| GET  | `/api/v1/programs` | The 9 seeded benefit programs |
| GET  | `/api/v1/programs/{code}/rules` | Rules for a program |
| POST | `/api/v1/eligibility/evaluate` | **Run the real engine** (one or all programs) |
| GET  | `/api/v1/audit?citizen_id=` | Audit records |
| GET  | `/api/v1/audit/{id}` | One audit record |
| GET  | `/api/v1/audit/{id}/verify` | Recompute SHA-256 → integrity check |
| POST | `/api/v1/auth/register` / `login` | JWT auth |
| GET  | `/api/v1/auth/me` | Current user (protected) |
| POST/GET/PATCH | `/api/v1/citizens` | Citizen profile CRUD (protected) |
| GET  | `/api/v1/reviews/queue` | Human-review escalation queue |
| POST | `/api/v1/reviews/{id}/decide` | Record a reviewer decision |

## Example

```bash
curl -X POST http://localhost:8000/api/v1/eligibility/evaluate \
  -H "Content-Type: application/json" \
  -d '{"profile":{"age":29,"state_of_residence":"TX","household_size":3,
       "annual_income":28000,"citizenship_status":"us_citizen","asset_value":500},
       "citizen_id":"c_sarah"}'
```

Returns real verdicts (SNAP/Medicaid/UI eligible for this profile), each with
the matched/failed rules, CFR citations, a confidence score, an escalation
decision, and a checksummed `audit_id`.

## Architecture notes

- **`bootstrap.py`** puts `packages/ai/src` on the path so the engine imports.
- **`rules_adapter.py`** converts the 9 programs' seed rules (`EligibilityRule`)
  into the engine's typed `RuleSpec` trees, including 2024 Federal Poverty Level
  thresholds. *This is the integration layer that was missing from the original
  scaffold.*
- **`engine_service.py`** runs the real `EligibilityEngine` (LLM off by default).
- **`db.py`** — async SQLAlchemy models; SQLite by default, Postgres-ready via
  `DATABASE_URL=postgresql+asyncpg://…`.
- **`security.py`** — PBKDF2 password hashing + HS256 JWT, stdlib-only.

### Going to true production (Postgres + LLM)

1. `DATABASE_URL=postgresql+asyncpg://user:pass@host/db` (models are portable).
2. `ENABLE_LLM=true` + `OPENAI_API_KEY=…` to turn on GPT-4.1 narration & OCR.
3. Swap the API's own audit table for the `init.sql` append-only Postgres schema
   with `CREATE RULE` enforcement if you want DB-level immutability.
