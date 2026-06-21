# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] — 2026-06-16 — Hackathon Submission

Initial submission for **USAII Global AI Hackathon 2026**.

### Added — AI Intelligence Layer (`packages/ai/`)

- **Multi-agent LangGraph orchestrator** with 6 agents (Intake, Eligibility, Prioritization, Explainability, Application Copilot, Escalation)
- **Benefits Knowledge Graph** with NetworkX (in-memory) + PostgreSQL (durable) representations
- **7-stage hybrid retrieval pipeline**: metadata filter → pgvector ANN → BM25 → Reciprocal Rank Fusion → graph expansion → cross-encoder rerank → context compression
- **9 production-quality seed programs**: SNAP, SSI, Medicaid, CHIP, Section 8, VA Health, Unemployment Insurance, CCDF Child Care, Pell Grant
- **28+ eligibility rules** with regulatory citations (7 CFR, 42 U.S.C., 24 CFR, etc.)
- **Explainable Eligibility Engine** with 11-operator rule engine, tri-valued logic, 6-factor confidence scoring, SHA-256-checksummed audit trail
- **Application Copilot** with GPT-4.1 Vision OCR, 6-check document verifier, 4-comparator contradiction detector, safe form autofill with sensitive-field blocklist, lifecycle timeline with renewal reminders, AI coach
- **Human-in-the-Loop Review System** with 3-tier escalation, atomic queue with per-case locks, skill-aware assignment (4 strategies), immutable audit log, 11 notification templates, 10-endpoint FastAPI router
- **2,700 LOC of unit tests** across 6 test files covering all major modules

### Added — Frontend (`apps/web/`)

- **Next.js 15** with App Router, server components by default
- **Complete design token system**: 6 brand colors with 10-step scales, 15+ custom shadows, 12 keyframe animations, semantic content/border colors
- **Production component library** (`packages/ui`): Button (5 variants), Card, Badge, ConfidenceMeter (linear + ring), Avatar, ProgressSteps
- **8 production pages**: marketing, login, dashboard, conversation, eligibility, documents, applications, admin review queue
- **Custom components**: Sidebar with collapse animation, Header with notification center, AppLayout, ChatInterface, EligibilityResultCard, BenefitsGrid, ExplainabilityPanel, DocumentUploadWidget, ApplicationTimeline, HumanReviewCard
- **Hackathon demo experience** (`apps/web/src/demo/`): fully scripted 7-step flow at `/demo` with Sarah Johnson character, deterministic and offline, adjustable speed (0.5×–3×), confetti, OCR scanner animation, typewriter text, count-up counters

### Added — Infrastructure

- Docker Compose for production and dev (Postgres + pgvector + Redis + API + worker + beat + web)
- Multi-stage Dockerfiles for API
- PostgreSQL schema with 10 tables, pgvector index, append-only rules on audit logs, hybrid search SQL function
- Knowledge graph schema (6 tables) with weighted full-text search
- Seed SQL for 8 federal programs with SNAP/SSI rules

### Added — Documentation

- Top-level [`README.md`](README.md) with judge-facing entry point
- [`JUDGES.md`](JUDGES.md) — 5-minute walkthrough cheat sheet
- [`DEMO_SCRIPT.md`](DEMO_SCRIPT.md) — word-for-word demo narration
- [`CONTRIBUTING.md`](CONTRIBUTING.md) with workflow + commit conventions
- [`docs/responsible-ai.md`](docs/responsible-ai.md) — code-level audit of 6 invariants
- [`docs/deployment.md`](docs/deployment.md) — Vercel + Fly.io + Supabase production guide
- [`docs/api-contracts.md`](docs/api-contracts.md) — REST API reference
- 6 module-level READMEs in `packages/ai/src/*/README.md` and `apps/web/src/demo/`
- 4 example workflow documents in `packages/ai/examples/`
- System architecture diagrams (Mermaid) in `docs/diagrams/`

### Added — Submission package

- [`LICENSE`](LICENSE) — MIT with responsible-use notice
- [`docs/SUBMISSION_AUDIT.md`](docs/SUBMISSION_AUDIT.md) — pre-submission audit + refactor plan
- Repository scorecard
- Architecture diagrams
- Demo script

### Stats at submission

- **16,600 LOC** Python (multi-agent AI + engines + APIs)
- **8,100 LOC** TypeScript (Next.js frontend + design system + demo)
- **2,700 LOC** tests (Python pytest)
- **6 module READMEs** + 4 example workflow docs
- **9 seed programs** with 28+ rules and regulatory citations

### Known limitations (deliberate scope cuts for hackathon)

- `RAGService` and `PostgresAuditBackend` ship as production-grade skeletons with in-memory fallbacks (work in demos, swap to real backends in production)
- No integration/e2e tests yet (unit coverage is solid)
- English-only content (architecture supports i18n)
- No native mobile app (web app is responsive)

### Acknowledgments

Built for the **USAII Global AI Hackathon 2026**. Not affiliated with any government agency.
