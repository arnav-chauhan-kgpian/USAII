# `@sentinel/ai` — Multi-agent intelligence layer

The brain of Sentinel — six AI agents, deterministic rule evaluation, hybrid retrieval, immutable audit. Imported as a library by the FastAPI backend.

## Package map

```
packages/ai/src/
├── agents/        ← 6 AI agents + base class with retry/validation
├── graphs/        ← LangGraph orchestrator (state + nodes + edges)
├── schemas/       ← Pydantic models (citizen, eligibility, conversation, etc.)
├── prompts/       ← System prompts (intake, eligibility, prioritization,
│                    explainability, application, escalation)
├── tools/         ← LangChain tools (KB, profile, calculations, audit)
├── memory/        ← Conversation memory + LangGraph checkpointer
├── services/      ← Top-level orchestrator + RAG + streaming
│
├── knowledge/     ← Benefits Knowledge Graph + Hybrid Retrieval ─┐
├── eligibility/   ← Rule engine + confidence + audit             │
├── application/   ← OCR + document intelligence + autofill       │  Each has
└── review/        ← Human-in-the-loop review system              │  its own
                                                                   │  README
                                                                   └──→ see below
```

Each major sub-package has its own README with API, examples, and tests:

| Module | What it does | README |
|---|---|---|
| **knowledge/** | Benefits graph + 7-stage hybrid retrieval pipeline | [`src/knowledge/README.md`](src/knowledge/README.md) |
| **eligibility/** | Rule engine (11 operators) + 6-factor confidence + audit trail | [`src/eligibility/README.md`](src/eligibility/README.md) |
| **application/** | OCR + verifier + contradiction detector + safe autofill + timeline | [`src/application/README.md`](src/application/README.md) |
| **review/** | Escalation engine + queue + assignment + audit + notifications + APIs | [`src/review/README.md`](src/review/README.md) |

## The 6 agents

| # | Agent | Source | Decides | LLM use |
|---|---|---|---|---|
| 1 | Intake | [`agents/intake_agent.py`](src/agents/intake_agent.py) | What to ask next, what to extract | Structured extraction |
| 2 | Eligibility | [`agents/eligibility_agent.py`](src/agents/eligibility_agent.py) | Verdict + confidence | Deterministic (temp=0.0) |
| 3 | Prioritization | [`agents/prioritization_agent.py`](src/agents/prioritization_agent.py) | Ranking strategy | Multi-criteria scoring |
| 4 | Explainability | [`agents/explainability_agent.py`](src/agents/explainability_agent.py) | Nothing — translates only | Narrative generation |
| 5 | Application Copilot | [`agents/application_copilot.py`](src/agents/application_copilot.py) | Checklist + form fill | Form mapping + drafting |
| 6 | Escalation | [`agents/escalation_agent.py`](src/agents/escalation_agent.py) | Whether to escalate (deterministic) | Package narrative only |

All agents extend [`BaseAgent`](src/agents/base.py) which provides:
- Exponential-backoff retry on `RateLimitError` / `APITimeoutError`
- Pydantic validation retry with error feedback
- Structured-output via OpenAI `beta.chat.completions.parse`
- Per-agent latency + token accounting

## The LangGraph orchestrator

```
            ┌─────────────────────────────────────────┐
            │              Router Node                 │
            └────────────────────┬─────────────────────┘
                                 │
        ┌────────────┬───────────┼───────────┬───────────┐
        ▼            ▼           ▼           ▼           ▼
     Intake    Eligibility   Prior.    Explain.   Application
        │            │           │           │           │
        └────────────┴───────────┴───────────┴───────────┘
                                 │
                                 ▼
                       Escalation Check
                          │            │
                  needs review?    no review
                       ▼              ▼
                  Escalate         Final response
                     │                │
                     └────────────────┘
```

Source: [`graphs/orchestrator_graph.py`](src/graphs/orchestrator_graph.py).

State is checkpointed per `conversation_id` so sessions resume after API restart.

## Installation

```bash
cd packages/ai
uv sync --all-extras        # or pip install -e ".[dev]"
```

## Testing

```bash
uv run pytest               # 60+ tests, 2.7K LOC
uv run pytest --cov=src --cov-report=html
```

## Examples

Working examples in [`examples/`](examples/):
- [`agent_examples.md`](examples/agent_examples.md) — input/output for each of the 6 agents
- [`eligibility_examples.md`](examples/eligibility_examples.md) — three confidence tiers walked through
- [`application_copilot_examples.md`](examples/application_copilot_examples.md) — 7 OCR + autofill workflows
- [`review_examples.md`](examples/review_examples.md) — 9 escalation → decision flows

## Responsible AI guarantees

Every guarantee enforced by this package is documented in [`docs/responsible-ai.md`](../../docs/responsible-ai.md). The headline:

| Promise | File |
|---|---|
| LLM never decides eligibility | [`eligibility/engine/eligibility_engine.py`](src/eligibility/engine/eligibility_engine.py) |
| Confidence always exposed | [`eligibility/confidence/scorer.py`](src/eligibility/confidence/scorer.py) |
| Sensitive fields never autofilled | [`application/forms/form_filler.py`](src/application/forms/form_filler.py) |
| Every action audit-logged | [`eligibility/audit/`](src/eligibility/audit/) + [`review/audit/`](src/review/audit/) |
| Escalates when uncertain | [`review/escalation/escalation_engine.py`](src/review/escalation/escalation_engine.py) |
| Cites regulations | [`knowledge/data/seed/seed_programs.py`](src/knowledge/data/seed/seed_programs.py) |
