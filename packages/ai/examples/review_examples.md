# Human-in-the-Loop Review System — Example Flows

End-to-end flows showing how every uncertainty becomes a transparent, auditable, human-decidable case.

---

## Flow 1 — High-confidence case → auto-approve, no human needed

```python
engine = EscalationEngine()
decision = engine.decide(
    ai_confidence=0.92, program_code="SNAP",
    contradictions=[], ocr_confidences={"doc_1": 0.94, "doc_2": 0.91},
)
```

```json
{
  "should_escalate": false,
  "tier": "auto_approve",
  "priority": "low",
  "reasons": [],
  "sla_hours": 48,
  "estimated_review_minutes": 0,
  "rationale": "AI confidence 92% ≥ 85% with no escalation signals → auto-approve."
}
```

No case is enqueued. The citizen is notified directly: "Your SNAP application was approved!"

---

## Flow 2 — Soft review (Tier 2): AI confident but signals exist

```python
decision = engine.decide(
    ai_confidence=0.72, program_code="SNAP",
    borderline_fields=[{"field": "annual_income", "actual": 33200, "threshold": 33500}],
)
```

```json
{
  "should_escalate": true,
  "tier": "soft_review",
  "priority": "medium",
  "reasons": ["borderline_income"],
  "sla_hours": 24,
  "estimated_review_minutes": 6,
  "required_skills": ["snap_specialist"],
  "rationale": "Tier: soft_review. Priority: medium. SLA: 24h. AI confidence: 72%. Triggers: borderline_income."
}
```

Reviewer sees the AI's recommendation prominently — soft review means "spot-check and confirm."

---

## Flow 3 — Hard review (Tier 3): contradiction + low confidence

```python
decision = engine.decide(
    ai_confidence=0.48, program_code="MEDICAID",
    contradictions=[
        {"severity": "blocking", "field": "annual_income"},
    ],
    estimated_annual_benefit_usd=24000,  # ~$2k/mo coverage value
)
```

```json
{
  "should_escalate": true,
  "tier": "hard_review",
  "priority": "high",
  "reasons": ["low_confidence", "contradictory_information", "high_value_decision"],
  "sla_hours": 12,
  "estimated_review_minutes": 23,
  "required_skills": ["senior", "medicaid_specialist"],
  "rationale": "Tier: hard_review. Priority: high. SLA: 12h. AI confidence: 48%. Triggers: low_confidence, contradictory_information, high_value_decision."
}
```

Reviewer decides from scratch — AI's recommendation is shown but de-emphasized.

---

## Flow 4 — Case package built for the reviewer

```python
builder = CaseBuilder()
case_package = builder.build(
    citizen_id="c_42",
    citizen_profile=jane_profile,
    eligibility_response=eligibility_resp,
    contradictions=[contradiction],
    documents=[paystub, tax_return],
    verification_reports=[paystub_verify, tax_verify],
    prior_audit_record_ids=["audit_old_1"],
)
```

### one_paragraph_summary (reviewer reads this first)
> Jane, 34 in CA (household of 3), applying for SNAP. AI verdict: partially eligible (confidence 62%). Escalated due to: 1 blocking contradiction(s) between profile and documents. AI recommends to request additional information from citizen. Reviewer to make final decision.

### Full payload
```json
{
  "citizen_id": "c_42",
  "program_code": "SNAP",
  "decision_id": "dec_1f3a",
  "ai_verdict": "partially_eligible",
  "ai_confidence": 0.62,
  "ai_eligible": true,
  "blocking_contradictions_count": 1,

  "ai_recommendation": "request_more_information",
  "ai_recommendation_rationale": "There is 1 blocking contradiction(s) between profile and documents. Ask the citizen to clarify before any final decision.",
  "ai_recommendation_confidence": 0.62,
  "risk_if_recommendation_followed": "Approving without resolving contradictions could result in retroactive recovery or eligibility denial later.",

  "evidence_for_eligibility": [
    {"type": "rule_evaluation", "description": "Gross income ≤ 130% FPL",
     "value": "$28,000", "source": "rule:SNAP_GROSS_INCOME",
     "confidence": 1.0, "supports_eligibility": true}
  ],
  "evidence_against_eligibility": [
    {"type": "profile_field", "description": "Tax return shows higher income",
     "value": {"profile": 28000, "document": 44000},
     "source": "contradiction:doc_tax_2024",
     "confidence": 0.64, "supports_eligibility": false}
  ],

  "unresolved_questions": [
    "Contradiction: Income mismatch — profile $28,000 vs tax return $44,000"
  ],
  "questions_for_citizen": [
    "You told us annual_income is '28000', but the document shows '44000'. Which is correct?"
  ],

  "documents": [
    {"document_id": "doc_paystub", "type": "pay_stub", "ocr_confidence": 0.91,
     "verification_status": "verified", "is_acceptable": true},
    {"document_id": "doc_tax_2024", "type": "tax_return", "ocr_confidence": 0.88,
     "verification_status": "verified", "is_acceptable": true}
  ],
  "ocr_confidences": {"doc_paystub": 0.91, "doc_tax_2024": 0.88},

  "eligibility_audit_record_id": "elig_audit_abc",
  "prior_audit_records": ["audit_old_1"]
}
```

---

## Flow 5 — Reviewer claims, decides, audit logs

```http
POST /review/cases/case_5fz/claim
x-reviewer-id: u_maria
```

```http
POST /review/cases/case_5fz/request-info
x-reviewer-id: u_maria
Content-Type: application/json

{
  "reviewer_notes": "Income discrepancy needs clarification. Pay stub annualized = $30k, tax return = $44k, citizen reported $28k. Need to know which is current.",
  "info_requested_from_citizen": [
    "What is your current annual income (counting all sources)?",
    "Has your job situation changed in the last 60 days?"
  ],
  "agreed_with_ai_recommendation": true,
  "time_spent_seconds": 412
}
```

Response:
```json
{
  "case_id": "case_5fz",
  "decision_id": "rdec_9b2a",
  "action": "request_more_information",
  "status": "completed",
  "audit_id": "audit_x4f7",
  "notification_count": 1,
  "message": "Decision 'request_more_information' recorded."
}
```

Behind the scenes:
1. `ReviewQueue.record_decision()` marks the case completed.
2. `ReviewAuditWriter.record_decision()` writes immutable audit event with SHA-256 checksum.
3. `NotificationDispatcher.dispatch()` sends to citizen:
   > **Quick question about your application**
   > Your case worker has a few questions to finish reviewing your application:
   >   • What is your current annual income (counting all sources)?
   >   • Has your job situation changed in the last 60 days?

---

## Flow 6 — Audit timeline + integrity verification

```http
GET /review/audit/case/case_5fz
```

```json
{
  "case_id": "case_5fz",
  "total_events": 5,
  "timeline": [
    {"event_type": "case.created",       "actor_role": "ai_agent", "occurred_at": "2025-01-15T14:32:09Z", "integrity_verified": true},
    {"event_type": "case.assigned",      "actor_role": "system",   "occurred_at": "2025-01-15T14:32:11Z", "integrity_verified": true},
    {"event_type": "notification.sent",  "actor_role": "system",   "occurred_at": "2025-01-15T14:32:11Z", "integrity_verified": true},
    {"event_type": "case.started",       "actor_role": "reviewer", "actor_id": "u_maria", "occurred_at": "2025-01-15T14:55:32Z", "integrity_verified": true},
    {"event_type": "decision.info_requested",
     "actor_role": "reviewer", "actor_id": "u_maria", "action": "request_more_information",
     "reason": "Income discrepancy needs clarification...",
     "occurred_at": "2025-01-15T15:02:24Z", "integrity_verified": true}
  ],
  "decisions": [
    {"action": "request_more_information", "reviewer_id": "u_maria",
     "agreed_with_ai": true, "at": "2025-01-15T15:02:24Z"}
  ],
  "notifications_sent": 2,
  "sla_breaches": 0,
  "times_reassigned": 0,
  "integrity_verified_count": 5,
  "integrity_failed_count": 0
}
```

Every event is checksummed. `integrity_failed_count > 0` would indicate tampering.

---

## Flow 7 — Assignment Engine matching

```python
engine = AssignmentEngine(strategy=AssignmentStrategy.BEST_MATCH)

case = ReviewCase(
    tier=ReviewTier.HARD_REVIEW, priority=ReviewPriority.URGENT,
    required_skills=[ReviewerSkill.MEDICAID_SPECIALIST, ReviewerSkill.SENIOR],
    case_package=..., sla_hours=4, ...
)

reviewers = [
    ReviewerProfile(user_id="u_junior", skills=[GENERALIST], seniority_level=1, current_active_case_count=2),
    ReviewerProfile(user_id="u_maria",  skills=[MEDICAID_SPECIALIST, SENIOR], seniority_level=3, current_active_case_count=3, quality_score=0.94),
    ReviewerProfile(user_id="u_carlos", skills=[MEDICAID_SPECIALIST], seniority_level=4, current_active_case_count=1, quality_score=0.97),
]

result = engine.assign(case, reviewers)
```

```json
{
  "case_id": "case_xyz",
  "reviewer_id": "u_carlos",
  "reviewer_name": "Carlos",
  "strategy_used": "best_match",
  "match_score": 0.85,
  "candidates_considered": 3,
  "candidates_skipped": {
    "u_junior": "junior_reviewer_for_hard_review"
  },
  "rationale": "Strategy: best_match. skills matched: medicaid_specialist · workload: 1/5 · quality: 97% · senior level 4 · score: 0.85"
}
```

Carlos beats Maria because of higher quality + lower current load, despite both having the medicaid_specialist skill.

---

## Flow 8 — SLA tracking

```python
tracker = SLATracker()
info = tracker.status(
    created_at=datetime(2025, 1, 15, 14, 30, 0),  # 2 hours ago
    sla_hours=4,
)
```

```json
{
  "sla_hours": 4,
  "sla_deadline": "2025-01-15T18:30:00Z",
  "hours_remaining": 2.0,
  "minutes_remaining": 120,
  "pct_window_used": 0.5,
  "status": "ok"
}
```

When 75% of the window is used: `status = "warning"` → SLA_WARNING notification fires.
When 90% used: `status = "critical"`.
When deadline passes: `status = "breached"` → SLA_BREACHED notification + audit event.

---

## Flow 9 — Reviewer stats (for management dashboards)

```python
viewer = ReviewAuditViewer(writer=writer)
stats = await viewer.reviewer_stats("u_maria")
```

```json
{
  "reviewer_id": "u_maria",
  "total_decisions": 248,
  "approved": 192,
  "rejected": 31,
  "info_requested": 21,
  "overrode_ai_count": 14,
  "agreed_with_ai_count": 234,
  "ai_agreement_rate": 0.9435
}
```

Calibration signal — if `ai_agreement_rate` drifts below 0.80 across the team, the AI model needs retraining or the confidence thresholds need adjusting.
