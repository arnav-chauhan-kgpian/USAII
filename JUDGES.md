# For Judges — 5-minute Walkthrough

> Welcome. This document is built specifically for you.
> If you have 5 minutes, read this. If you have 30, follow the deep-dive links.

---

## 1. The 30-second pitch

**Sentinel** is an AI case worker that helps low-income Americans discover, understand, and apply for public benefits they qualify for — **for free**, **in minutes**, **with full explainability**.

It is **not** a chatbot. It is a coordinated multi-agent system with deterministic rule evaluation, hybrid retrieval, explainable confidence scoring, and a human-in-the-loop review system that activates automatically when the AI is uncertain.

---

## 2. The 90-second demo

```bash
git clone <repo> && cd sentinel
cp .env.example .env.local
pnpm install
pnpm dev
# Open http://localhost:3000/demo
```

The `/demo` route plays **Sarah Johnson's** journey end-to-end. It is **deterministic** (no API calls, no randomness, no network), takes **5 minutes**, and adjustable in speed. Use the speed dropdown (top-right) to control pacing.

Sarah is 29, single mother of two in Austin, TX, makes $28,000/year. The demo shows her discover **$1,616/month in benefits** plus free healthcare for her kids.

For the word-for-word demo narration, see **[`DEMO_SCRIPT.md`](DEMO_SCRIPT.md)**.

---

## 3. Why this isn't a chatbot — three differentiators

### 3.1 The LLM doesn't decide eligibility — the rule engine does

A deterministic rule engine (`packages/ai/src/eligibility/`) evaluates typed rule trees with 11 operators (`<=`, `IN`, `RANGE`, `BOOLEAN`, `EXISTS`, etc.) and tri-valued logic (`PASS` / `FAIL` / `INDETERMINATE`). The LLM is consulted only to translate that decision into warm, plain-language explanations. The LLM **cannot contradict** the rule engine.

→ See [`packages/ai/src/eligibility/README.md`](packages/ai/src/eligibility/README.md)

### 3.2 Hybrid retrieval, not plain RAG

The retrieval engine combines four signals: **semantic similarity** (pgvector) + **lexical search** (PostgreSQL FTS) + **structured metadata filtering** + **knowledge graph traversal**. Results are fused with Reciprocal Rank Fusion, reranked with a cross-encoder, and compressed to a token budget — before any LLM sees them.

→ See [`packages/ai/src/knowledge/README.md`](packages/ai/src/knowledge/README.md)

### 3.3 Human review activates when AI is uncertain

A pure-Python escalation engine routes cases to one of three tiers:

| Tier | Confidence | What happens |
|---|---|---|
| Auto-approve | ≥ 0.85 + no signals | No human needed |
| Soft review | 0.60 – 0.85 | Human spot-checks |
| Hard review | < 0.60 | Human decides |

Every case package includes: AI verdict, confidence breakdown, rule citations, document OCR confidence, contradictions, AI's recommendation, risk-if-wrong, and questions for the citizen. Reviewer can decide in under 5 minutes without re-running the AI. Every action is immutably audit-logged with SHA-256 integrity.

→ See [`packages/ai/src/review/README.md`](packages/ai/src/review/README.md)

---

## 4. By the numbers

| Category | Number |
|---|---|
| **Lines of code** | 16,600 Python + 8,100 TypeScript |
| **AI agents** | 6 (Intake / Eligibility / Prioritization / Explainability / Application Copilot / Escalation) |
| **Unit tests** | 2,700 LOC across 6 test files |
| **Seed programs** | 9 (SNAP, SSI, Medicaid, CHIP, Section 8, VA Health, UI, CCDF, Pell) |
| **Eligibility rules** | 28+ with regulatory citations |
| **Document types supported** | 17 (driver's license, passport, pay stub, tax return, etc.) |
| **Form templates** | 3 (SNAP, Medicaid, SSI) |
| **Notification kinds** | 11 |
| **OCR confidence factors** | 6 (per-field, classification, overall, etc.) |

---

## 5. The 6 AI agents (one paragraph each)

1. **Intake Agent** — Builds a structured `CitizenProfile` from natural conversation. Detects contradictions silently. Estimates extraction confidence per field. Asks ONE question per turn.

2. **Eligibility Agent** — Given a profile and retrieved rules, determines eligibility per program. Deterministic (`temp=0.0`). Cites regulations. Distinguishes hard vs. soft requirements. Returns confidence per result.

3. **Prioritization Agent** — Multi-criteria ranking (35% financial impact + 25% urgency + 15% ease + 15% goal alignment + 10% approval likelihood). Outputs a citizen-friendly recommendation.

4. **Explainability Agent** — Critical for responsible AI. Transforms decisions into human-readable explanations. Every claim must trace to a rule citation or citizen-provided fact. Cannot fabricate.

5. **Application Copilot** — Walks the citizen through actually getting the benefit. Document checklist + autofilled forms (never SSN/signature) + next-best-actions + submission readiness.

6. **Escalation Agent** — When AI confidence < 0.70 or contradictions exist, builds the full handoff package. Pure-Python `should_escalate()` gate (deterministic, testable) + AI-generated package content.

→ Coordinated via **LangGraph orchestrator** at [`packages/ai/src/graphs/orchestrator_graph.py`](packages/ai/src/graphs/orchestrator_graph.py).

---

## 6. Responsible AI invariants (enforced in code)

| Promise | Where it's enforced |
|---|---|
| Never invent eligibility | `packages/ai/src/eligibility/engine/` — LLM gets verdict as INPUT, cannot override |
| Never hide uncertainty | `ConfidenceScorer` exposes 6-factor breakdown in every response |
| Never autofill SSN / signature / PIN | `packages/ai/src/application/forms/form_filler.py:AUTOFILL_BLACKLIST` |
| Never act without audit trail | SHA-256 checksum on every `AuditRecord`, append-only DB rules |
| Always escalate when uncertain | Pure-Python `escalation_engine.py:should_escalate()` |
| Always cite regulations | `regulatory_citation` field propagates from KG → engine → response → UI |

→ See [`docs/responsible-ai.md`](docs/responsible-ai.md) for the full audit.

---

## 7. Where to look (annotated repo map)

If you have **5 more minutes** after the demo, here's where to look:

| Want to see... | Open this |
|---|---|
| The orchestrator graph | [`packages/ai/src/graphs/orchestrator_graph.py`](packages/ai/src/graphs/orchestrator_graph.py) |
| Rule engine + 11 operators | [`packages/ai/src/eligibility/rules/`](packages/ai/src/eligibility/rules/) |
| Hybrid retrieval pipeline | [`packages/ai/src/knowledge/retrieval/hybrid_retriever.py`](packages/ai/src/knowledge/retrieval/hybrid_retriever.py) |
| Confidence scorer (6 factors) | [`packages/ai/src/eligibility/confidence/scorer.py`](packages/ai/src/eligibility/confidence/scorer.py) |
| Escalation engine (tier decisions) | [`packages/ai/src/review/escalation/escalation_engine.py`](packages/ai/src/review/escalation/escalation_engine.py) |
| Audit trail with checksums | [`packages/ai/src/review/audit/audit_writer.py`](packages/ai/src/review/audit/audit_writer.py) |
| The frontend design system | [`apps/web/tailwind.config.ts`](apps/web/tailwind.config.ts) + `packages/ui/` |
| The demo state machine | [`apps/web/src/demo/story/useDemoStore.ts`](apps/web/src/demo/story/useDemoStore.ts) |

---

## 8. What we'd build next (transparent roadmap)

Not in this submission — but signaling honest scope:

- Pre-built integrations with state benefit portals (currently the citizen still applies on the state site, even if every field is pre-filled)
- Multi-language support (the architecture supports it; only English content is shipped)
- Mobile app (the web app is responsive but a native app would help low-bandwidth users)
- Production wiring of `RAGService` and `PostgresAuditBackend` (in-memory backends ship for the demo)

---

## 9. Quick links

- 📖 **Top-level [`README.md`](README.md)** — full overview
- 🎬 **[`DEMO_SCRIPT.md`](DEMO_SCRIPT.md)** — word-for-word demo narration
- 🏗️ **[`docs/diagrams/architecture.md`](docs/diagrams/architecture.md)** — system diagrams
- ✅ **[`docs/responsible-ai.md`](docs/responsible-ai.md)** — AI safety enforcement
- 🚢 **[`docs/deployment.md`](docs/deployment.md)** — production deployment notes
- 📋 **[`docs/api-contracts.md`](docs/api-contracts.md)** — REST API reference
- 🤝 **[`CONTRIBUTING.md`](CONTRIBUTING.md)** — how to contribute

---

## 10. Contact

Built for the **USAII Global AI Hackathon 2026**.

Not affiliated with any government agency. Always verify eligibility with official program channels.

License: [MIT](LICENSE)
