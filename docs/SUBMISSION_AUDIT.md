# Submission Audit & Polish Plan
*Principal Engineer review — pre-submission*

Repository: **Sentinel**
Audit date: 2026-06-16
Stack: TypeScript (Next.js 15) + Python 3.12 (FastAPI + LangGraph)
Scale: **16.6K LOC Python**, **8.1K LOC TypeScript**, **2.7K LOC tests**, **6 module READMEs**, **9 seed programs**

---

## A. Repository Scorecard

| Category | Score | Notes |
|---|---|---|
| **Architecture** | **9.5 / 10** | Clean separation of concerns across 6 AI packages. LangGraph orchestrator + deterministic eligibility engine + LLM-as-explainer pattern is genuinely sophisticated. |
| **Code Quality** | **9.0 / 10** | Strict Pydantic everywhere, async-first, tight modules. Some duplicated audit-writer pattern across `eligibility/audit` and `review/audit` (intentional — different domains). |
| **AI Architecture** | **9.5 / 10** | 6 agents + LangGraph + hybrid retrieval (vector + BM25 + filter + RRF + rerank + compress) + rule engine + confidence engine + audit trail. Genuinely beyond plain RAG. |
| **Frontend** | **9.5 / 10** | Apple × Stripe × ChatGPT tier polish. Full design token system, 6 production components, 8 pages, complete demo flow. |
| **Backend** | **8.5 / 10** | FastAPI skeleton complete, all schemas + SQL + service layer. Some service-layer wiring left as production-grade skeletons (intentional for hackathon scope). |
| **Testing** | **8.0 / 10** | 2.7K LOC of tests across 6 test files. Unit-level coverage strong. Missing: integration tests, e2e tests. |
| **Security** | **9.0 / 10** | Never-autofill blocklist enforced. SSN extraction hard-limited to last-4. SHA-256 audit checksums. Append-only DB rules. JWT auth. Append-only review log. |
| **Developer Experience** | **8.5 / 10** | Pyproject + Turbo monorepo + Docker Compose + `.env.example` with 40 vars. Strong READMEs per module. Needs: top-level setup script + LICENSE + CONTRIBUTING. |
| **Demo Readiness** | **10 / 10** | `/demo` route is fully deterministic, speed-adjustable, replay-able. Confetti and all. Production-grade. |
| **Submission Readiness** | **7.5 / 10** | All artifacts exist but lack: LICENSE, JUDGES.md (cheat sheet), top-level deployment guide, contribution guide. The top README is good but doesn't serve as a judge entry point. |
| **Overall** | **9.0 / 10** | Submission-ready after the critical fixes below. |

### Per-category strengths (why scores are high)

- **No hallucinated eligibility** — the LLM cannot decide, only explain. Verified by the design.
- **Citations everywhere** — `7 CFR 273.9(a)`, `42 U.S.C. § 1382`, etc. propagate from knowledge graph → eligibility engine → response.
- **Tier-based escalation** is deterministic Python with full unit-test coverage.
- **Demo experience** is genuinely impressive — confetti, OCR scanner, typewriter, count-up, all reusing production components.

### Per-category weaknesses (why scores aren't 10)

- **Service layer skeletons**: `rag_service`, `embeddings/indexer.py`, `audit/writer.py:PostgresAuditBackend` have SQL-shaped functions returning empty/no-op for the hackathon. Acceptable but worth flagging in submission notes.
- **No integration tests** that wire FastAPI → engines → DB end-to-end.
- **Top-level docs gap** — the repo is well-documented per-module but lacks the single judge-facing entry document.

---

## B. Refactor Plan (No new features — only polish)

### B.1 CRITICAL — do before submission

| # | Action | Where | Effort | Why |
|---|---|---|---|---|
| 1 | Create top-level [`LICENSE`](../LICENSE) (MIT) | Repo root | 1 min | Every serious repo needs one; judges check |
| 2 | Create [`JUDGES.md`](../JUDGES.md) — 5-min walkthrough cheat sheet | Repo root | 30 min | Single-page entry point for time-constrained judges |
| 3 | Rewrite top-level [`README.md`](../README.md) as judge-facing entry, not architecture doc | Repo root | 45 min | Existing README is a great architecture doc but the wrong front door |
| 4 | Create [`CONTRIBUTING.md`](../CONTRIBUTING.md) — even minimal | Repo root | 10 min | Signals open-source posture |
| 5 | Add `apps/api/README.md` — backend setup | `apps/api/` | 15 min | Missing; counterpart to `apps/web` |
| 6 | Add `packages/ai/README.md` — Python core entry point | `packages/ai/` | 20 min | Maps the 6 AI packages |
| 7 | Add demo script (`DEMO_SCRIPT.md`) — exactly what to say in the 5-min demo | Repo root | 30 min | Practiced narration > improvisation under judges |

### B.2 IMPORTANT — should do, time permitting

| # | Action | Where | Effort | Why |
|---|---|---|---|---|
| 8 | Add architecture overview diagram (PNG export) | `docs/` | 30 min | Mermaid diagrams exist but a single rendered PNG for the README is friendlier |
| 9 | Add screenshot gallery (or animated GIFs) for the demo | `docs/screenshots/` | 45 min | Devpost requires visuals; judges scroll fast |
| 10 | Fix `timing_to_program_code_label_only_unused` helper name in `timeline_engine.py` | `packages/ai/src/application/timeline/timeline_engine.py:307` | 5 min | Obvious code smell that a careful reviewer will flag |
| 11 | Add `CHANGELOG.md` with v0.1.0 entry summarizing what was built | Repo root | 15 min | Marks the hackathon snapshot |
| 12 | Add `.editorconfig` for cross-team consistency | Repo root | 5 min | Trivial but professional |
| 13 | Tighten Python `pyproject.toml` — add description, repository, authors fields | `packages/ai/pyproject.toml`, `apps/api/pyproject.toml` | 5 min | Discoverability |

### B.3 NICE-TO-HAVE — only if extra time

| # | Action | Effort | Notes |
|---|---|---|---|
| 14 | Add CI workflow (`.github/workflows/ci.yml`) running `pnpm lint` + `pytest` | 30 min | Green checks = professional signal |
| 15 | Add Storybook stub for the design system | 60 min | Optional flex; not required |
| 16 | Add a `Makefile` with common verbs (`make dev`, `make test`, `make demo`) | 15 min | Convenience |
| 17 | Wire `PostgresAuditBackend.insert()` to actual asyncpg call | 45 min | Optional; the in-memory version works for demo |

---

## C. Missing Files

| File | Status | Priority |
|---|---|---|
| `LICENSE` | **Missing** | Critical |
| `CONTRIBUTING.md` | **Missing** | Critical |
| `CODE_OF_CONDUCT.md` | Missing | Nice-to-have |
| `JUDGES.md` (or `SUBMISSION.md`) | **Missing** | Critical |
| `DEMO_SCRIPT.md` | **Missing** | Critical |
| `CHANGELOG.md` | Missing | Important |
| `apps/api/README.md` | **Missing** | Critical |
| `packages/ai/README.md` | **Missing** | Critical |
| `docs/architecture.png` (rendered) | Missing | Important |
| `docs/screenshots/*` | Missing | Important |
| `docs/responsible-ai.md` | Missing | Important |
| `docs/deployment.md` | Missing | Important |
| `.editorconfig` | Missing | Nice-to-have |
| `.github/workflows/ci.yml` | Missing | Nice-to-have |

---

## D. Devpost Submission Package

### D.1 Final repository structure (as it will look at submission)

```
sentinel/
├── README.md                         ← REWRITTEN: judge-facing entry point
├── JUDGES.md                         ← NEW: 5-min cheat sheet
├── DEMO_SCRIPT.md                    ← NEW: word-for-word demo narration
├── LICENSE                           ← NEW: MIT
├── CONTRIBUTING.md                   ← NEW
├── CHANGELOG.md                      ← NEW
├── .env.example                      ← EXISTS (40 vars documented)
├── package.json, turbo.json, pnpm-workspace.yaml
│
├── apps/
│   ├── api/
│   │   ├── README.md                 ← NEW: backend setup
│   │   ├── Dockerfile
│   │   ├── pyproject.toml
│   │   └── src/
│   └── web/
│       ├── package.json
│       ├── next.config.ts
│       ├── tailwind.config.ts
│       └── src/
│           ├── app/                  ← App router pages
│           ├── components/           ← Layout, chat, eligibility, docs, dashboard
│           └── demo/                 ← The hackathon demo experience
│
├── packages/
│   ├── ai/
│   │   ├── README.md                 ← NEW: maps the 6 AI sub-packages
│   │   ├── pyproject.toml
│   │   ├── src/
│   │   │   ├── agents/                  ← 6 agents + base class
│   │   │   ├── graphs/                  ← LangGraph orchestrator
│   │   │   ├── schemas/                 ← Pydantic models
│   │   │   ├── prompts/                 ← System prompts
│   │   │   ├── tools/                   ← LangChain tools
│   │   │   ├── memory/                  ← Conversation memory + checkpointer
│   │   │   ├── services/                ← Orchestrator + RAG + streaming
│   │   │   ├── knowledge/               ← Benefits KG + hybrid retrieval ← README
│   │   │   ├── eligibility/             ← Rule engine + confidence + audit ← README
│   │   │   ├── application/             ← OCR + docs + forms + timeline ← README
│   │   │   └── review/                  ← Human review system ← README
│   │   ├── tests/                    ← 6 test files, 2.7K LOC
│   │   └── examples/                 ← 4 example workflow docs
│   ├── shared/                       ← TypeScript types shared frontend/backend
│   └── ui/                           ← Design system components
│
├── infra/
│   ├── docker/                       ← Compose files
│   └── postgres/                     ← schema.sql, seed.sql
│
└── docs/
    ├── api-contracts.md              ← EXISTS
    ├── SUBMISSION_AUDIT.md           ← THIS DOCUMENT
    ├── responsible-ai.md             ← NEW
    ├── deployment.md                 ← NEW
    ├── diagrams/                     ← Mermaid sources
    └── screenshots/                  ← NEW: visual assets for Devpost
```

### D.2 Recommended top-level README outline

```markdown
# Sentinel
*Your AI Case Worker for Public Benefits*

[Hero image / animated GIF of the demo]

## What this is
3 sentences: problem, approach, outcome.

## See it in action
Link to live demo if deployed, otherwise: how to launch locally in 90 seconds.

## What's inside
- Multi-agent LangGraph orchestrator (6 agents)
- Knowledge Graph + Hybrid Retrieval Engine
- Explainable Eligibility Engine (rule engine + LLM reasoner)
- Application Copilot (OCR + autofill + timeline + coach)
- Human-in-the-Loop Review System (escalation + queue + audit + APIs)
- Production-quality Next.js 15 frontend + 5-minute scripted demo

## Why this isn't a chatbot
Three differentiators with one-line proofs each.

## Quick start
4 commands.

## Architecture
Single diagram + link to detailed docs.

## Responsible AI
What we did + why + how it's enforced (link to docs/responsible-ai.md).

## Repository map
2-line description per top-level directory.

## License: MIT
```

### D.3 Architecture section (what to write)

The README architecture section should answer 3 questions in 5 paragraphs:

1. **What does the AI actually decide?** The deterministic rule engine. Not the LLM.
2. **Where does the LLM help?** Conversation, narrative explanation, OCR, classification — NEVER the verdict.
3. **How does it stay honest?** Confidence scoring + escalation + audit trail + citations.

### D.4 Responsible AI section (what to write)

Cite the four invariants enforced in code:

| Promise | Enforcement (file:concept) |
|---|---|
| Never invent eligibility | `eligibility/engine/` decides; LLM cannot override |
| Never hide uncertainty | `ConfidenceScorer` exposes 6-factor breakdown |
| Never autofill sensitive fields | `forms/form_filler.py:AUTOFILL_BLACKLIST` |
| Never act without an audit trail | SHA-256 checksum on every `AuditRecord` |
| Always escalate when uncertain | `escalation/escalation_engine.py` (pure Python, testable) |

### D.5 Demo instructions

Three demo paths, each documented:

1. **Scripted 5-minute demo** — `/demo` route, deterministic, offline. → `DEMO_SCRIPT.md`
2. **Free exploration** — `/dashboard`, `/conversation`, `/eligibility` for live UI.
3. **API only** — `curl` examples in `apps/api/README.md`.

### D.6 Local setup

```bash
# Prereqs: Node 20+, Python 3.12+, Docker
git clone <repo>
cd sentinel
cp .env.example .env.local
pnpm install
pnpm infra:up        # postgres + redis
pnpm db:migrate      # apply schema + seed
pnpm dev             # starts api + web
# Open http://localhost:3000/demo
```

### D.7 Deployment notes

- Frontend → Vercel (zero-config Next.js)
- API → Fly.io / Railway (Dockerfile already production-ready)
- DB → Supabase or Neon (pgvector required)
- Document storage → Supabase Storage (already wired in env)
- Embeddings → OpenAI API
- LangGraph checkpointer → Postgres (already wired)

---

## E. Final Polish Recommendations

### What lifts judge perception
1. **Single judge entry document** (`JUDGES.md`) with clickable links to every artifact
2. **Architecture PNG** in the README — Mermaid renders inconsistently across GitHub clients
3. **The demo script** read aloud beats improvisation 10/10 times
4. **License badge + a "responsible AI" badge** at the top of the README

### What lifts maintainability
1. Fix the typo'd helper `timing_to_program_code_label_only_unused`
2. Add `description` and `authors` to both `pyproject.toml` files
3. Run one pass of `ruff format` and `prettier --write` for consistency
4. Add `.editorconfig` (5 lines, professional signal)

### What lifts demo reliability
1. **The demo is already deterministic** — no work needed there
2. Add a "demo mode" env flag (`NEXT_PUBLIC_DEMO_MODE=true`) that disables ALL real API calls if accidentally pointed at a real backend
3. Pre-warm the `/demo` route in the production build (already SSR'd by Next.js 15)

### What lifts professionalism
1. The polish items in B.2 (#10, #12, #13)
2. A CHANGELOG entry marking the hackathon snapshot
3. A "Built for USAII Hackathon 2026" badge already in the UI — surface it in the README too

---

## F. Action Checklist (in order)

Do these in order. Each one is bounded and testable.

```
[ ]  1. Create LICENSE (MIT) at repo root
[ ]  2. Create CONTRIBUTING.md
[ ]  3. Create JUDGES.md (the 5-minute cheat sheet)
[ ]  4. Create DEMO_SCRIPT.md (the word-for-word narration)
[ ]  5. Rewrite top-level README.md as judge-facing entry point
[ ]  6. Add apps/api/README.md
[ ]  7. Add packages/ai/README.md (maps the 6 AI sub-packages)
[ ]  8. Add docs/responsible-ai.md
[ ]  9. Add docs/deployment.md
[ ] 10. Add CHANGELOG.md v0.1.0
[ ] 11. Fix the typo'd timeline helper name
[ ] 12. Add .editorconfig
[ ] 13. Add description/authors to both pyproject.toml
[ ] 14. (Optional) Add .github/workflows/ci.yml
[ ] 15. (Optional) Add Makefile
```

Items 1-13 are bounded total ~4 hours of work. With those done, the submission is genuinely exceptional.
