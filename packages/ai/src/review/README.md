# Human-in-the-Loop Review System

> **The AI never pretends certainty.** Every uncertain decision becomes a transparent, auditable, human-decidable case.

When the AI is uncertain, it escalates. When it escalates, it builds a self-contained case package the reviewer can decide in under five minutes. Every action — by AI, system, or human — is recorded in an append-only audit log with SHA-256 integrity checks. Every state transition fires the right notification.

## The three tiers

| Tier | Confidence | What happens |
|---|---|---|
| **AUTO_APPROVE** | ≥ 0.85 + no escalation signals | No human review — citizen notified directly |
| **SOFT_REVIEW** | 0.60 – 0.85, OR ≥ 0.85 with signals | Human spot-checks; AI's recommendation is shown prominently |
| **HARD_REVIEW** | < 0.60 | Human decides from scratch; AI's recommendation is one of many inputs |

## Architecture

```
   EligibilityResponse + Documents + Contradictions
                          │
                          ▼
              ┌─────────────────────────┐
              │   EscalationEngine      │  ← Pure Python, no LLM.
              │  determines tier +      │     Auditable, testable.
              │  priority + SLA +       │
              │  required skills        │
              └────────────┬────────────┘
                           │
                           ▼
              ┌─────────────────────────┐
              │   CaseBuilder           │  ← Self-contained case package
              │  one_paragraph_summary  │     with everything the reviewer
              │  + evidence_for/against │     needs in < 5 min.
              │  + ai_recommendation    │
              │  + audit refs           │
              └────────────┬────────────┘
                           │
                           ▼
              ┌─────────────────────────┐
              │   ReviewQueue           │  ← Atomic claim(),
              │  enqueue / list /       │     SLA-aware sorting,
              │  claim / assign /       │     per-case locking
              │  reassign / decide      │
              └────────────┬────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌────────────────┐  ┌────────────────┐  ┌────────────────┐
│ AssignmentEng. │  │ AuditWriter    │  │ Notification   │
│ skill +        │  │ append-only,   │  │ Dispatcher     │
│ capacity +     │  │ SHA-256        │  │ in-app/email/  │
│ quality match  │  │ checksum       │  │ SMS/Slack/WS   │
└────────────────┘  └────────────────┘  └────────────────┘
                           │
                           ▼
              ┌─────────────────────────┐
              │   Review Dashboard API  │  ← FastAPI router
              │  GET /cases             │     8 endpoints
              │  POST /cases/:id/...    │
              └─────────────────────────┘
```

## Package layout

```
src/review/
├── escalation/escalation_engine.py        — Tier + priority + SLA + skill decision
├── case_builder/case_builder.py           — Assembles self-contained CasePackage
├── review_queue/
│   ├── queue.py                           — Atomic queue with per-case locks
│   └── sla_tracker.py                     — Deadline / warning / critical / breached
├── assignments/assignment_engine.py       — 4 strategies (best_match default)
├── audit/
│   ├── audit_writer.py                    — Checksum, append-only persist
│   └── audit_viewer.py                    — Read-side, diff, integrity, reviewer stats
├── notifications/
│   ├── notification_dispatcher.py         — Channel-pluggable + retry + audit
│   └── templates.py                       — 11 notification kinds
├── api/
│   ├── router.py                          — FastAPI endpoints
│   └── schemas.py                         — Request/response models
└── schemas/                               — Pydantic models for everything
```

## Escalation reasons (11 distinct signals)

| Reason | Detected from |
|---|---|
| `low_confidence` | `ai_confidence < 0.60` |
| `contradictory_information` | Blocking contradictions in document data |
| `missing_critical_documents` | Required docs not yet uploaded |
| `borderline_income` | Income within 5% of FPL-based threshold |
| `ocr_uncertainty` | Any uploaded doc with OCR confidence < 0.70 |
| `conflicting_eligibility_rules` | Rule trace has conflicting hard requirements |
| `high_value_decision` | Annual benefit value > $12k AND confidence < 0.80 |
| `sensitive_case` | DV, immigration, trafficking flags → URGENT + senior |
| `policy_exception` | Appeal or hardship exception |
| `citizen_requested_human` | Explicit citizen request |
| `document_profile_mismatch` | Non-blocking but inconsistent |

## CasePackage contents

Every escalated case includes:

- **Headline summary** — 3-5 sentences reviewer reads first
- **Citizen profile snapshot** — full state at time of decision
- **AI verdict** + confidence + breakdown
- **Rules matched / failed / indeterminate** with citations
- **Documents** with OCR confidence + verification status
- **Contradictions** (sorted by severity)
- **Evidence for / against** eligibility (typed list)
- **AI recommendation** + rationale + risk-if-wrong + alternative decisions
- **Open questions** + scripted questions for the citizen
- **Audit refs** — eligibility audit ID + prior audit IDs

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/review/cases` | List queue with filters + smart sort |
| GET | `/review/cases/:id` | Full case detail + audit timeline |
| POST | `/review/cases/:id/claim` | Atomically claim in-progress |
| POST | `/review/cases/:id/approve` | Approve with mandatory notes |
| POST | `/review/cases/:id/reject` | Reject with mandatory notes |
| POST | `/review/cases/:id/request-info` | Ask citizen specific questions |
| POST | `/review/cases/:id/reassign` | Transfer to another reviewer |
| POST | `/review/cases/:id/escalate` | Bump tier + priority |
| GET | `/review/audit/:audit_id` | Single audit event |
| GET | `/review/audit/case/:case_id` | Full audit history with integrity verification |

## Audit invariants

Every action records:

| Field | Always populated |
|---|---|
| `audit_id` | UUID |
| `event_type` | Enum (one of 18 event kinds) |
| `case_id` | The case |
| `actor_id` | Reviewer user_id OR `ai_agent` OR `system` |
| `actor_role` | reviewer / supervisor / citizen / system / ai_agent |
| `before_state` / `after_state` | For mutations |
| `ai_confidence_at_action` | The AI's confidence when the human decided |
| `checksum` | SHA-256 over canonical content |
| `engine_version` + `review_version` | For replay |

## Responsible AI invariants

| Invariant | How it's enforced |
|---|---|
| **Confidence always exposed** | `CasePackage.ai_confidence` + full `confidence_breakdown` |
| **Limitations always exposed** | `unresolved_questions`, `risk_if_recommendation_followed`, `alternative_decisions` |
| **Missing info always exposed** | `unresolved_questions`, `questions_for_citizen` |
| **Rule citations always exposed** | `citations[]` propagated from eligibility engine |
| **Audit history always exposed** | `GET /review/audit/case/:id` with integrity check |
| **Never hide uncertainty** | Decision endpoints require `agreed_with_ai_recommendation` boolean — disagreement is first-class |
| **Never invent documents** | CasePackage's `documents` list is a snapshot from the OCR pipeline |
| **Never invent eligibility** | Rule trace is propagated from the deterministic eligibility engine |
| **Never override humans** | Reviewer decisions are final; AI's recommendation is informational |

## Assignment strategies

| Strategy | Algorithm |
|---|---|
| `LEAST_LOADED` | Pick reviewer with lowest active case count |
| `ROUND_ROBIN` | Distribute evenly (sorted by user_id, rotating index) |
| `SKILL_WEIGHTED` | Maximize matched required_skills; tie-break by load |
| `BEST_MATCH` (default) | Composite: 0.40 skills + 0.25 capacity + 0.15 quality + 0.10 seniority + 0.10 speed |

All strategies enforce eligibility filters: on-shift, available, under max_concurrent_cases, senior level ≥ 2 for HARD_REVIEW, DV_TRAINED for sensitive cases.

## 11 notification templates

Reviewer-facing: `review_required`, `review_reassigned`, `sla_warning`, `sla_breached`, `high_value_decision`, `unusual_pattern`.

Citizen-facing: `case_under_review`, `more_documents_needed`, `info_requested`, `case_approved`, `case_rejected`, `case_escalated`.

All templates are non-bureaucratic — citizen-facing notifications use warm, plain language. Reviewer-facing notifications include direct CTA routes.

## Tests

[`test_review.py`](../../tests/test_review.py) covers:
- All escalation tier decisions + 11 reason detections
- CaseBuilder snapshot quality + recommendation derivation
- Queue atomicity (double-claim prevention) + reassignment
- SLATracker tier transitions
- AssignmentEngine all 4 strategies + skill enforcement
- AuditWriter checksum integrity + append-only enforcement
- AuditViewer stats + reviewer agreement rate
- NotificationDispatcher delivery + retry
- End-to-end escalation → assignment → decision → audit → notification

## Examples

See [`examples/review_examples.md`](../../examples/review_examples.md) for 9 documented flows:
1. Auto-approve (no escalation)
2. Soft review (Tier 2)
3. Hard review (Tier 3) with contradictions
4. CasePackage payload structure
5. Reviewer claim → decide → audit
6. Audit timeline + integrity verification
7. Assignment engine matching
8. SLA tracking lifecycle
9. Reviewer stats for management dashboards
