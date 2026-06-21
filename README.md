<div align="center">

# 🏛️ Sentinel

### *The First Benefits AI That Knows When Not To Decide.*

## 🚀 [**Live Demo → sentinel-web-3dcy.onrender.com**](https://sentinel-web-3dcy.onrender.com)

[![Live Demo](https://img.shields.io/badge/live_demo-online-22C55E?style=for-the-badge)](https://sentinel-web-3dcy.onrender.com)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Built with: LangGraph](https://img.shields.io/badge/built_with-LangGraph-2563EB)](https://langchain-ai.github.io/langgraph/)
[![Frontend: Next.js 15](https://img.shields.io/badge/frontend-Next.js_15-black)](https://nextjs.org)
[![AI: GPT-4.1](https://img.shields.io/badge/AI-GPT--4.1-14B8A6)](https://platform.openai.com)
[![Responsible AI](https://img.shields.io/badge/responsible_AI-enforced_in_code-22C55E)](docs/responsible-ai.md)

**[🌐 Live Demo](https://sentinel-web-3dcy.onrender.com)** · **[For Judges → `JUDGES.md`](JUDGES.md)** · **[Demo Script → `DEMO_SCRIPT.md`](DEMO_SCRIPT.md)** · **[Responsible AI Audit](docs/responsible-ai.md)** · **[Architecture](#-architecture-diagram)**

</div>

---

## 1. Try it live — nothing to install

**▶ [https://sentinel-web-3dcy.onrender.com](https://sentinel-web-3dcy.onrender.com)**

| Live URL | What it is |
|---|---|
| **[/demo](https://sentinel-web-3dcy.onrender.com/demo)** | The 5-minute scripted demo (Sarah's journey) |
| **[/demo/audit](https://sentinel-web-3dcy.onrender.com/demo/audit)** | Live trust layer — real-time audit stream with SHA-256 verification |
| **[/demo/agents](https://sentinel-web-3dcy.onrender.com/demo/agents)** | Live multi-agent execution view |

> Hosted on Render's free tier — if the page is slow to load the first time, the
> service is waking from idle (~30s cold start). Refresh once and it's instant.

### Or run it locally

```bash
git clone https://github.com/yoloboy474/USAII && cd USAII
pnpm install && pnpm dev
```

The demo is 100% client-side — no backend, database, or API key required — and
**fully deterministic and offline-capable**. Same outcome every time.
Speed-adjustable from 0.5× to 3×. Local URLs: `http://localhost:3000/demo`,
`/demo/audit`, `/demo/agents`.

> Optional: `docker compose -f infra/docker/docker-compose.yml up` runs the full
> stack (Postgres + Redis + API) if you have Docker.

---

## 2. Demo

![Demo GIF placeholder — see `docs/screenshots/demo.gif`](docs/screenshots/demo.gif)

> *Demo recording: Sarah Johnson discovers $1,616/month in benefits in 8 minutes. The emotional peak is at 4:00 — when the AI escalates a borderline housing case to a senior case worker, saying "this case is too important for me to decide alone."*

---

## 3. The problem

Twenty-five percent of Americans eligible for public benefits never receive them.

**$60 billion** in unclaimed benefits flows back to the Treasury every year. It's not because applicants don't qualify. It's because:

- Each program has its own application — SNAP, Medicaid, SSI, CHIP, Section 8, TANF, WIC, LIHEAP, CCDF, Pell. Sarah would need to navigate ten separate state portals.
- The eligibility rules are in federal regulations she can't read (`7 CFR 273.9(a)`).
- Case workers are overworked — Texas has one for every 1,200 applicants.
- Documentation requirements are opaque — "proof of residency" means different things to different programs.

The current system optimizes for *not paying out by mistake.* The result is that it doesn't pay out at all.

---

## 4. The solution

**Sentinel** is a multi-agent system that helps eligible Americans discover, understand, and apply for the benefits they qualify for — with full auditability for the agencies that approve them.

A citizen has a natural-language conversation. Behind that conversation, six AI agents coordinate through a LangGraph orchestrator:

| Agent | Job |
|---|---|
| **1. Intake** | Builds a structured citizen profile from conversation |
| **2. Eligibility** | Evaluates the profile against 28+ rules per program |
| **3. Prioritization** | Ranks results by multi-criteria score |
| **4. Explainability** | Translates rule decisions into citable narrative |
| **5. Application Copilot** | Walks the citizen through document collection + form fill |
| **6. Escalation** | Routes uncertain cases to human reviewers |

In Sarah's demo: 28 rules evaluated, 12 citations gathered, 4 programs approved, 1 case escalated, $1,616/month in benefits — in 8 minutes.

---

## 5. Why we are different

> **"The First Benefits AI That Knows When Not To Decide."**

Most AI systems optimize for *answering.* Ours optimizes for *knowing when uncertainty is dangerous.*

- If confidence is low → **the AI escalates.**
- If information conflicts → **the AI explains.**
- If regulations are ambiguous → **humans decide.**

Trust isn't a feature here. It's the architecture.

| Most "AI for benefits" pitches | Sentinel |
|---|---|
| Single LLM with a system prompt | 6 specialized agents coordinated through LangGraph |
| LLM decides eligibility | Deterministic rule engine decides; LLM only explains |
| Citations are hallucinated | Citations propagate by reference from knowledge graph |
| "94% confident" with no breakdown | 6-factor confidence decomposition exposed in UI |
| No audit trail | Every action SHA-256 checksummed, append-only DB rules enforced |
| "Trust us, it works" | Open the `/demo/audit` view and watch the audit stream in real time |
| Confetti is the climax | The AI escalating to a human is the climax |

→ See [`JUDGES.md`](JUDGES.md) for the 5-minute walkthrough.

---

## 6. Architecture diagram

```
                            ┌──────────────────────────────┐
   Citizen conversation ──▶ │  Multi-Agent LangGraph        │
                            │  Orchestrator                  │
                            └──────────────┬─────────────────┘
                                           │
        ┌──────────────────────────────────┼──────────────────────────────────┐
        ▼                                  ▼                                  ▼
┌─────────────────┐               ┌──────────────────┐              ┌──────────────────┐
│ Knowledge Graph │               │   Eligibility    │              │  Application     │
│ + Hybrid        │  ◀── RAG ──   │   Engine         │              │  Copilot         │
│ Retrieval       │               │                  │              │                  │
│                 │               │  Rule Engine     │              │  OCR + Verify +  │
│ • pgvector      │               │  + LLM Reasoner  │              │  Autofill +      │
│ • BM25 (FTS)    │               │  + Confidence    │              │  Timeline +      │
│ • Metadata      │               │  + Audit         │              │  AI Coach        │
│ • NetworkX      │               │                  │              │                  │
└─────────────────┘               └────────┬─────────┘              └──────────────────┘
                                           │
                                           │ confidence < 0.85?
                                           ▼
                            ┌────────────────────────────────┐
                            │  Human-in-the-Loop Review      │
                            │                                │
                            │  Escalation → Case Builder →   │
                            │  Queue → Assignment →          │
                            │  Decision → Audit →            │
                            │  Notification                  │
                            └────────────────────────────────┘
```

Full diagrams: [`docs/diagrams/`](docs/diagrams/)

---

## 7. Multi-agent workflow

The six agents coordinate through a **LangGraph state machine** with checkpointing. State persists per `conversation_id` — sessions resume after restart.

```
[Router] ─┐
          ├─▶ [Intake]          → builds profile incrementally
          ├─▶ [Eligibility]     → evaluates rules deterministically
          ├─▶ [Prioritization]  → ranks results
          ├─▶ [Explainability]  → generates citable explanations
          ├─▶ [Application]     → builds checklist + autofills forms
          └─▶ [Escalation Gate] → routes uncertain cases to humans
                    │
                    ▼
                [Final Response] → streamed to UI as SSE
```

Each agent extends `BaseAgent` with:
- Exponential-backoff retry on rate limits
- Pydantic schema validation with feedback retry
- Per-agent token + latency accounting
- Structured outputs via `client.beta.chat.completions.parse`

Code: [`packages/ai/src/graphs/orchestrator_graph.py`](packages/ai/src/graphs/orchestrator_graph.py)
**Visualize live**: [`/demo/agents`](http://localhost:3000/demo/agents)

---

## 8. Knowledge graph

9 federal/state programs seeded as a typed knowledge graph. 7 edge types. 4 entity types. Backed by both **NetworkX** (in-memory) and **PostgreSQL + pgvector** (durable).

```
Citizen ──[ELIGIBLE_FOR]──▶ Benefit
Benefit ──[HAS_RULE]──────▶ EligibilityRule
Benefit ──[REQUIRES]──────▶ DocumentRequirement
Benefit ──[HAS_APPLICATION]▶ ApplicationProcess
Benefit ──[RELATED_TO]────↔ Benefit
```

**Hybrid retrieval pipeline** — not plain RAG:

1. **Metadata filter** — state, program type, level, tags (10–100× pre-filter)
2. **Vector ANN** — pgvector cosine, top-30
3. **BM25** — PostgreSQL `ts_rank_cd` over weighted A/B/C/D fields, top-30
4. **Reciprocal Rank Fusion** — scale-invariant merge
5. **Graph expansion** — 1-hop along `RELATED_TO` edges
6. **Cross-encoder rerank** — BGE / fallback LLMReranker
7. **Context compression** — per-benefit cap + Jaccard dedupe + token budget

Code: [`packages/ai/src/knowledge/`](packages/ai/src/knowledge/README.md)

---

## 9. Explainable eligibility

Eligibility is **not** decided by the LLM. It is decided by a deterministic typed rule engine.

```
ProfileValidator → RuleEvaluator → Verdict Resolver → ConfidenceScorer → LLMReasoner → AuditWriter
                   (deterministic) (deterministic)   (deterministic)    (narrative only)
```

11 operators supported: `==`, `!=`, `>`, `<`, `>=`, `<=`, `IN`, `NOT_IN`, `EXISTS`, `RANGE`, `BOOLEAN` (plus `CONTAINS` and `REGEX`).

**Tri-valued logic**: `PASS` / `FAIL` / `INDETERMINATE`. Missing data never silently fails a rule — it propagates as `INSUFFICIENT_DATA` to the verdict.

**6-factor confidence scoring** with 3 penalties:

| Factor | Weight |
|---|---|
| profile_completeness | 0.25 |
| rule_coverage | 0.30 |
| evidence_quality | 0.20 |
| hard_requirement_clear | 0.10 |
| llm_certainty | 0.15 |
| − contradiction penalty | −0.10/each |
| − borderline penalty | −0.05/each |
| − assumption penalty | −0.05/each |

The breakdown is exposed in every response and rendered in the UI's ExplainabilityPanel.

Code: [`packages/ai/src/eligibility/`](packages/ai/src/eligibility/README.md)
**Visualize live**: [`/demo/audit`](http://localhost:3000/demo/audit)

---

## 10. Human escalation

Three confidence tiers:

| Tier | Confidence | What happens |
|---|---|---|
| **AUTO_APPROVE** | ≥ 0.85 + no signals | No human needed |
| **SOFT_REVIEW** | 0.60 – 0.85 | Human spot-checks AI recommendation |
| **HARD_REVIEW** | < 0.60 | Human decides from scratch |

The escalation gate is **pure Python** — testable, deterministic, no LLM involved. 11 escalation signals: low confidence, contradictory information, missing critical documents, borderline income, OCR uncertainty, conflicting rules, high-value decisions, sensitive cases, citizen requests, document/profile mismatches.

When triggered, the `CaseBuilder` assembles a self-contained package the reviewer can decide in under 5 minutes:
- AI verdict + confidence breakdown
- Rule trace with citations
- Documents + OCR confidence
- Contradictions
- AI's recommendation + risk-if-wrong
- Scripted questions for the citizen

The reviewer's decision is recorded with reviewer notes, agreement-with-AI flag, time spent, and an immutable audit event.

Code: [`packages/ai/src/review/`](packages/ai/src/review/README.md)

---

## 11. Responsible AI

Every promise this system makes is enforced **in code**, not policy.

| Promise | Enforcement |
|---|---|
| Never invent eligibility | `eligibility/engine/` — LLM cannot override rule engine |
| Never hide uncertainty | `ConfidenceScorer` exposes 6-factor breakdown on every response |
| Never autofill sensitive fields | `application/forms/form_filler.py:AUTOFILL_BLACKLIST` (SSN, signature, PIN, bank #, CVV) |
| Never act without audit | SHA-256 checksum on every `AuditRecord`, append-only DB rules |
| Always escalate when uncertain | Pure-Python `escalation_engine.py:should_escalate()` |
| Always cite regulations | `regulatory_citation` field propagates from KG → engine → response → UI |

Full audit: [`docs/responsible-ai.md`](docs/responsible-ai.md)

---

## 12. Audit system

Every decision is auditable. Every action is sealed.

**What gets recorded:**
- Citizen profile snapshot at decision time
- Full rule list with version
- Verdict + confidence + 6-factor breakdown
- AI reasoning + regulatory citations
- Engine + AI model versions
- SHA-256 checksum over canonical JSON

**Where it's stored:**
- `eligibility_audit` table for eligibility decisions
- `review_audit` table for reviewer actions
- Both enforce append-only via `CREATE RULE no_update / no_delete`

**How it's verified:**
- `AuditViewer.verify_integrity(audit_id)` recomputes the SHA-256 and compares
- Tampered records detected automatically on read
- Full replay supported — re-run the engine with the snapshotted inputs and reproduce the verdict

**See it live:** [`/demo/audit`](http://localhost:3000/demo/audit) — a streaming visualization of audit events as they happen, with SHA-256 verification stamps.

Code: [`packages/ai/src/eligibility/audit/`](packages/ai/src/eligibility/audit/) + [`packages/ai/src/review/audit/`](packages/ai/src/review/audit/)

---

## 13. Docker setup

```bash
# Production: full stack with postgres, redis, api, worker, beat, web
docker compose -f infra/docker/docker-compose.yml up

# Development: infra only (api + web run locally with hot reload)
docker compose -f infra/docker/docker-compose.dev.yml up -d
pnpm dev
```

The `Dockerfile`s are production-grade:
- Multi-stage build
- Non-root `appuser`
- Healthcheck on `/health`
- 4 uvicorn workers + uvloop + httptools

PostgreSQL ships with `pgvector` + `pg_trgm` extensions and the full schema (knowledge graph + audit tables with append-only rules).

Full deployment guide: [`docs/deployment.md`](docs/deployment.md)

---

## 14. Local development

```bash
# Prereqs: Node 20+, Python 3.12+, Docker

# 1. Install dependencies
pnpm install                       # frontend + workspaces
cd packages/ai && uv sync --all-extras && cd ../..

# 2. Configure
cp .env.example .env.local
# Edit .env.local — at minimum set:
#   OPENAI_API_KEY
#   JWT_SECRET_KEY (run: openssl rand -hex 32)

# 3. Spin up infra
pnpm infra:up                      # postgres + redis via docker

# 4. Apply schema + seed
pnpm db:migrate

# 5. Run dev servers
pnpm dev                           # api (8000) + web (3000)

# 6. Open the demo
open http://localhost:3000/demo

# 7. Run tests
cd packages/ai && uv run pytest
```

### Repository map

```
sentinel/
├── JUDGES.md                        ← Start here if judging
├── DEMO_SCRIPT.md                   ← Word-for-word demo narration
├── README.md                        ← You are here
│
├── apps/
│   ├── api/                         ← FastAPI backend (Python 3.12)
│   └── web/                         ← Next.js 15 frontend
│       └── src/demo/                ← Deterministic 5-min hackathon demo
│           ├── trust/               ← Live audit + agent execution views
│           ├── scenarios/           ← 7 demo scenes
│           ├── seed/                ← Sarah's scripted data
│           └── animations/          ← Confetti, OCR scanner, typewriter
│
├── packages/
│   ├── ai/                          ← Multi-agent intelligence layer
│   │   └── src/
│   │       ├── agents/              ← 6 AI agents
│   │       ├── graphs/              ← LangGraph orchestrator
│   │       ├── knowledge/           ← Benefits KG + hybrid retrieval
│   │       ├── eligibility/         ← Rule engine + confidence + audit
│   │       ├── application/         ← OCR + autofill + timeline
│   │       └── review/              ← Human-in-the-loop system
│   ├── shared/                      ← TypeScript types
│   └── ui/                          ← Design system components
│
├── infra/
│   ├── docker/                      ← Compose files
│   └── postgres/                    ← schema.sql, seed.sql
│
└── docs/                            ← Deep-dive docs
    ├── responsible-ai.md            ← Code-level audit of guarantees
    ├── deployment.md                ← Production deployment guide
    ├── diagrams/                    ← System diagrams (Mermaid)
    ├── api-contracts.md             ← REST API reference
    └── FINAL_AUDIT.md               ← Pre-submission audit
```

### By the numbers

| Metric | Value |
|---|---|
| Python LOC | 16,600 |
| TypeScript LOC | 8,100 |
| Unit tests | 2,700 LOC |
| AI agents | 6 |
| Eligibility rules | 28+ with regulatory citations |
| Seed programs | 9 |
| Document types | 17 |
| Notification kinds | 11 |

---

## 📜 License

[MIT](LICENSE) with responsible-use notice. Not affiliated with any government agency. Always verify eligibility with official program channels.

---

## 🏆 USAII Global AI Hackathon 2026

**Submission package:**
- 📖 [`JUDGES.md`](JUDGES.md) — 5-minute judge walkthrough
- 🎬 [`DEMO_SCRIPT.md`](DEMO_SCRIPT.md) — word-for-word demo narration
- ✅ [`docs/responsible-ai.md`](docs/responsible-ai.md) — code-level AI safety audit
- 🚢 [`docs/deployment.md`](docs/deployment.md) — production deployment
- 📋 [`docs/api-contracts.md`](docs/api-contracts.md) — REST API reference
- 🏗️ [`docs/diagrams/`](docs/diagrams/) — system diagrams
- 🔍 [`docs/FINAL_AUDIT.md`](docs/FINAL_AUDIT.md) — pre-submission audit
- 🤝 [`CONTRIBUTING.md`](CONTRIBUTING.md) — contribution workflow
