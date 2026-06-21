# Responsible AI — How Guarantees Are Enforced in Code

Most AI products claim responsible AI in their marketing.
We enforce it in the architecture itself.

This document is a code-level audit of the six promises this system makes and the specific files / mechanisms that enforce each one.

---

## The six invariants

| # | Promise | Enforcement type |
|---|---|---|
| 1 | Never invent eligibility | Architectural — LLM has no decision authority |
| 2 | Never hide uncertainty | Mandatory output schema fields |
| 3 | Never autofill sensitive fields | Hard blocklist with field-type check |
| 4 | Never act without audit | SHA-256 checksum + append-only DB rules |
| 5 | Always escalate when uncertain | Deterministic Python gate |
| 6 | Always cite regulations | Required field on every rule |

---

## Invariant 1 — The LLM never decides eligibility

### Why this matters
A chatbot that says "you qualify" is unaccountable. There's no way to contest a decision that came from "the model said so." Every benefits agency in the US requires audit trails for decisions; a black-box LLM can't provide them.

### How it's enforced

**File:** [`packages/ai/src/eligibility/engine/eligibility_engine.py`](../packages/ai/src/eligibility/engine/eligibility_engine.py)

The pipeline is:
```
ProfileValidator → RuleEvaluator → Verdict Resolver → ConfidenceScorer → LLMReasoner → AuditWriter
```

The `RuleEvaluator` is a typed expression tree walker — pure Python, no LLM. The verdict is determined before the LLM is ever called.

**File:** [`packages/ai/src/eligibility/reasoning/reasoner.py`](../packages/ai/src/eligibility/reasoning/reasoner.py)

The system prompt explicitly forbids the LLM from contradicting the rule engine:

> "You do NOT make the eligibility decision. It has already been made by a deterministic rule engine. You receive the verdict and rule outcomes as INPUT. Your only job is to explain what the rule engine decided, in plain language."

The LLM's structured output schema (`ReasoningOutput`) contains no verdict field — it can't return one even if it tried.

### How to verify
Run `pytest packages/ai/tests/test_eligibility.py::TestEligibilityEngine` — tests confirm same inputs always produce same verdict + confidence, even when the LLM is mocked to return arbitrary output.

---

## Invariant 2 — Uncertainty is never hidden

### Why this matters
"95% confident" is a promise. Promises in AI need scaffolding behind them or they erode trust.

### How it's enforced

**File:** [`packages/ai/src/eligibility/confidence/scorer.py`](../packages/ai/src/eligibility/confidence/scorer.py)

Every eligibility response includes a `confidence_breakdown` with:

| Factor | Weight |
|---|---|
| `profile_completeness` | 0.25 |
| `rule_coverage` | 0.30 |
| `evidence_quality` | 0.20 |
| `hard_requirement_clear` | 0.10 |
| `llm_certainty` | 0.15 |

Plus three penalties:
- `contradiction_penalty`: −0.10 per contradiction (max 3)
- `borderline_penalty`: −0.05 per borderline value (max 3)
- `assumption_penalty`: −0.05 per assumed value

When the overall score is below 0.85, the system populates `why_not_higher` with a plain-language list of contributing factors. This propagates to the UI's ExplainabilityPanel.

### How to verify
Run `pytest packages/ai/tests/test_eligibility.py::TestConfidenceScorer` — tests confirm every factor is bounded [0, 1] and the breakdown is reproducible.

---

## Invariant 3 — Sensitive fields are never autofilled

### Why this matters
Convenience is not worth the risk of pre-filling an SSN, signature, or bank PIN that ends up in the wrong place. The citizen must always supply these themselves.

### How it's enforced

**File:** [`packages/ai/src/application/forms/form_filler.py`](../packages/ai/src/application/forms/form_filler.py)

```python
AUTOFILL_BLACKLIST: set[str] = {
    "ssn", "social_security_number", "ssn_full",
    "signature", "signature_image", "esignature",
    "pin", "pin_code", "atm_pin", "bank_pin",
    "password", "passcode",
    "bank_account_number", "bank_routing_number",
    "credit_card", "credit_card_number", "cvv", "card_security_code",
}

AUTOFILL_SENSITIVE_TYPES: set[str] = {
    "ssn", "signature", "password", "pin",
}
```

Both the field ID *and* the field type are checked. If either matches, the field is set to `None`, marked `needs_review`, and added to the `AutofillReport.sensitive_skipped_field_ids` list.

### Additional protection — OCR
**File:** [`packages/ai/src/application/ocr/prompts.py`](../packages/ai/src/application/ocr/prompts.py)

The field extractor system prompt instructs the LLM:

> "For ssn_last4, ONLY extract the last 4 digits. Never extract a full SSN. For bank account numbers, ONLY extract last 4 digits."

### How to verify
`test_application_copilot.py::TestFormFiller::test_never_autofills_ssn` and `::test_never_autofills_signature` are mandatory passing tests.

---

## Invariant 4 — Every action has an audit trail

### Why this matters
Decisions about benefits affect rent, food, and healthcare. Six months later, if a decision is contested, the original inputs and reasoning must be recoverable.

### How it's enforced

**File:** [`packages/ai/src/eligibility/audit/writer.py`](../packages/ai/src/eligibility/audit/writer.py)
**File:** [`packages/ai/src/review/audit/audit_writer.py`](../packages/ai/src/review/audit/audit_writer.py)

Every `AuditRecord` contains:
- Full citizen profile snapshot
- Full rule list with versions
- Verdict + confidence + breakdown
- Reasoning + citations
- Engine + AI model versions
- SHA-256 checksum over canonical JSON

The checksum is computed in `_compute_checksum()` and verified on read by `verify_checksum()`. If anyone tampers with the JSONB payload, `verify_integrity()` returns False.

### Append-only enforcement

**SQL:** [`packages/ai/src/knowledge/sql/schema.sql`](../packages/ai/src/knowledge/sql/schema.sql) and the eligibility schema:

```sql
CREATE RULE no_update_audit_logs AS ON UPDATE TO audit_logs DO INSTEAD NOTHING;
CREATE RULE no_delete_audit_logs AS ON DELETE TO audit_logs DO INSTEAD NOTHING;
```

The `InMemoryReviewAuditBackend` enforces the same:

```python
async def insert(self, event: ReviewAuditEvent) -> str:
    if event.audit_id in self._events:
        raise ValueError("Audit event already exists — append-only")
```

### Replay capability

**File:** [`packages/ai/src/eligibility/audit/viewer.py`](../packages/ai/src/eligibility/audit/viewer.py)

`AuditViewer.replay_inputs(audit_id)` returns everything needed to re-run the engine and reproduce the verdict — citizen profile snapshot, full rules, engine version, AI model.

### How to verify
- `test_eligibility.py::TestAudit::test_audit_tampering_detected`
- `test_review.py::TestReviewAudit::test_tampered_event_fails_integrity`

---

## Invariant 5 — Uncertain cases escalate automatically

### Why this matters
"AI confidence" must translate to *behavior*. If the system says it's uncertain, it must act uncertain.

### How it's enforced

**File:** [`packages/ai/src/review/escalation/escalation_engine.py`](../packages/ai/src/review/escalation/escalation_engine.py)

`EscalationEngine.decide()` is **pure Python** — no LLM. The decision tree is:

```
confidence < 0.60                                       → HARD_REVIEW
0.60 ≤ confidence < 0.85                                → SOFT_REVIEW
confidence ≥ 0.85 AND any escalation signal             → SOFT_REVIEW
confidence ≥ 0.85 AND no signals                        → AUTO_APPROVE
```

Escalation signals (11 detection paths):
- Contradictory information
- Missing critical documents
- Borderline income (within 5% of threshold)
- OCR uncertainty (any doc < 0.70)
- Conflicting eligibility rules
- High-value decision (> $12k/yr with confidence < 0.80)
- Sensitive case (DV, immigration, trafficking)
- Citizen requested human

### How to verify
`test_review.py::TestEscalationEngine` has 14 unit tests covering every tier and every signal.

---

## Invariant 6 — Every rule cites a regulation

### Why this matters
A benefit decision must be defensible against an agency audit. Without regulatory citations, an AI's decision is a "trust me" claim.

### How it's enforced

**File:** [`packages/ai/src/knowledge/entities.py`](../packages/ai/src/knowledge/entities.py)

The `EligibilityRule` Pydantic model includes `regulatory_citation: str | None`. While the type allows None, the seed data ([`seed_programs.py`](../packages/ai/src/knowledge/data/seed/seed_programs.py)) populates a citation for every rule — `7 CFR 273.9(a)`, `42 U.S.C. § 1382`, `24 CFR 5.603`, etc.

These citations propagate through the engine:
1. `RuleSpec.citation` ← copied from knowledge graph
2. `RuleHit.citation` ← attached to every evaluated rule
3. `EligibilityResponse.citations` ← collected on the response
4. `CasePackage.citations` ← attached to every reviewed case
5. UI: `ExplainabilityPanel` displays them with the rule that matched

### How to verify
Inspect any eligibility response in the demo at `/demo` step 3-4. Every rule card has a citation in the corner.

---

## What we don't claim

We don't claim:
- The AI is infallible. Confidence scoring exists *because* it isn't.
- The system replaces human case workers. The architecture is built around supporting them.
- This is a substitute for official benefits determination. The MIT LICENSE explicitly disclaims it.
- We've solved bias. Confidence calibration and human review are mitigations; bias detection requires ongoing measurement we haven't built into this hackathon submission.

## What's left to add

For a production deployment, we would add:
- **Disparate impact monitoring** — track decision rates and confidence distributions by demographic to detect drift
- **Periodic re-calibration** — measure reviewer agreement rates and adjust tier thresholds quarterly
- **Multi-language audit content** — every citation and reasoning string should be available in the citizen's language
- **Explicit opt-out from AI** — the `citizen_requested_human` escalation signal exists; the UI should surface it as a single click on every screen
- **Data residency controls** — audit log location should be configurable for state-by-state compliance

These are scope-limited by the hackathon, not by the architecture. The system is built to accept all of them without restructuring.
