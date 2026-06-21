# Eligibility Engine — Example Cases

End-to-end examples of the Explainable Eligibility Engine across the three confidence tiers.

---

## Example 1 — HIGH confidence (0.95): clean eligibility

### Input
```python
profile = CitizenProfile(
    first_name="Jane", age=34, state_of_residence="CA",
    household_size=3, number_of_children=2,
    annual_income=28000.0, monthly_income=2333.33,
    income_type="unemployed", citizenship_status="us_citizen",
    is_disabled=False, is_veteran=False, is_pregnant=False,
    housing_status="rented", marital_status="single",
)

rules = [
    RuleSpec(rule_code="SNAP_GROSS_INCOME", ...
        expression=RuleLeaf("annual_income", LTE, 33500)),
    RuleSpec(rule_code="SNAP_CITIZENSHIP", ...
        expression=RuleLeaf("citizenship_status", IN, ["us_citizen", ...])),
    RuleSpec(rule_code="SNAP_HOUSEHOLD", ...
        expression=RuleLeaf("household_size", GTE, 1)),
]
```

### Output
```json
{
  "decision_id": "8e3f...",
  "eligible": true,
  "verdict": "eligible",
  "benefit_id": "benefit_snap",
  "program_code": "SNAP",
  "confidence": 0.94,
  "escalation_required": false,

  "matched_rules": [
    {
      "rule_code": "SNAP_GROSS_INCOME",
      "description": "Gross income ≤ $33,500 (130% FPL for 3)",
      "citation": "7 CFR 273.9(a)",
      "passed": true,
      "actual_value": 28000,
      "expected": 33500,
      "operator": "<=",
      "is_hard_requirement": true
    },
    {
      "rule_code": "SNAP_CITIZENSHIP",
      "description": "US citizen or qualified non-citizen",
      "citation": "7 CFR 273.4",
      "passed": true,
      "actual_value": "us_citizen",
      "expected": ["us_citizen", "permanent_resident", "refugee", "asylee"],
      "operator": "in",
      "is_hard_requirement": true
    },
    {
      "rule_code": "SNAP_HOUSEHOLD",
      "passed": true, "actual_value": 3, "expected": 1, "operator": ">="
    }
  ],
  "failed_rules": [],
  "missing_information": [],
  "assumptions": [
    { "field": "asset_value", "assumed_value": 0.0,
      "reason": "Assets not mentioned; assumed below all thresholds.",
      "confidence_impact": 0.05 }
  ],

  "one_line_summary": "You qualify for SNAP with high confidence.",
  "reasoning": "Based on your household income of $28,000 for 3 people, you're at about 95% of the Federal Poverty Level — well below the 130% SNAP threshold. Your US citizenship and household size also meet requirements. You can apply confidently.",
  "why_eligible": [
    "Household income of $28,000 for 3 people is below the $33,500 SNAP threshold (7 CFR 273.9(a)).",
    "You're a US citizen, meeting the citizenship requirement (7 CFR 273.4).",
    "Household size of 3 satisfies the minimum 1-person requirement."
  ],
  "why_not_eligible": [],
  "suggested_next_steps": [
    "Gather: proof of income, government ID, and a recent utility bill.",
    "Apply online via your state's SNAP portal (typically takes 25 minutes).",
    "Expect a determination within 30 days."
  ],

  "citations": [
    { "rule_code": "SNAP_GROSS_INCOME", "citation": "7 CFR 273.9(a)", "authority": "federal_regulation" },
    { "rule_code": "SNAP_CITIZENSHIP",  "citation": "7 CFR 273.4",    "authority": "federal_regulation" }
  ],

  "confidence_breakdown": {
    "overall": 0.94,
    "tier": "high",
    "requires_review": false,
    "factors": [
      { "name": "profile_completeness",     "score": 0.92, "weight": 0.25, "weighted_contribution": 0.230 },
      { "name": "rule_coverage",            "score": 1.00, "weight": 0.30, "weighted_contribution": 0.300 },
      { "name": "evidence_quality",         "score": 0.95, "weight": 0.20, "weighted_contribution": 0.190 },
      { "name": "hard_requirement_clear",   "score": 1.00, "weight": 0.10, "weighted_contribution": 0.100 },
      { "name": "llm_certainty",            "score": 0.92, "weight": 0.15, "weighted_contribution": 0.138 }
    ],
    "penalties": [
      { "name": "assumption_penalty", "weighted_contribution": -0.05, "is_penalty": true,
        "explanation": "1 assumption(s) used due to missing data." }
    ]
  },

  "audit_record_id": "5c7d...",
  "engine_version": "1.0.0",
  "duration_ms": 1247
}
```

---

## Example 2 — MEDIUM confidence (0.72): borderline + missing document

### Input
```python
profile = CitizenProfile(
    age=28, state_of_residence="TX",
    household_size=2, annual_income=32000,  # borderline: 33500 threshold
    income_type="self_employed",            # harder to verify
    citizenship_status="permanent_resident",
    field_confidences={"annual_income": 0.70},  # extracted with low confidence
)
```

### Output (abbreviated)
```json
{
  "eligible": true,
  "verdict": "eligible",
  "confidence": 0.72,
  "escalation_required": false,

  "matched_rules": [
    { "rule_code": "SNAP_GROSS_INCOME", "passed": true,
      "actual_value": 32000, "expected": 33500 },
    { "rule_code": "SNAP_CITIZENSHIP", "passed": true,
      "actual_value": "permanent_resident" }
  ],

  "one_line_summary": "You likely qualify for SNAP — but income is borderline.",
  "reasoning": "Your reported $32,000 income is just under the $33,500 SNAP threshold for a 2-person household. Self-employment income can be tricky to verify, so I'm not 100% certain. I'd recommend applying and bringing recent 1099s or bank statements.",

  "confidence_breakdown": {
    "overall": 0.72,
    "tier": "medium",
    "requires_review": false,
    "why_not_higher": "evidence_quality: 70% (Extraction confidence on fields used by the matched rules.) · 1 field(s) within 5% of a hard threshold. · 1 assumption(s) used due to missing data.",
    "penalties": [
      { "name": "borderline_penalty",  "weighted_contribution": -0.05 },
      { "name": "assumption_penalty",  "weighted_contribution": -0.05 }
    ]
  },

  "suggested_next_steps": [
    "Gather 3 months of self-employment records (1099s, bank statements, receipts).",
    "Apply via your state portal — you'll have an income interview.",
    "Mention the self-employment so the case worker uses correct income calculation."
  ]
}
```

---

## Example 3 — LOW confidence (0.40): contradiction → escalate

### Input
```python
profile = CitizenProfile(
    age=42, state_of_residence="NY",
    household_size=2,
    annual_income=22000,      # reported
    monthly_income=2500,      # implies $30,000 — contradiction
    income_type="mixed",
    citizenship_status="us_citizen",
    detected_contradictions=["annual_income ($22,000) vs monthly_income×12 ($30,000) differ by 36%"],
)
```

### Output
```json
{
  "eligible": false,
  "verdict": "requires_human",
  "confidence": 0.40,
  "escalation_required": true,

  "matched_rules": [
    { "rule_code": "SNAP_CITIZENSHIP", "passed": true,
      "actual_value": "us_citizen" }
  ],
  "failed_rules": [
    { "rule_code": "SNAP_GROSS_INCOME", "passed": true,
      "actual_value": 22000, "expected": 33500,
      "used_assumption": false }
  ],

  "one_line_summary": "Your SNAP eligibility needs a human review — income reports don't match.",
  "reasoning": "Your reported annual income ($22,000) and monthly income (which works out to $30,000/year) don't line up. Rather than guess wrong, I'm routing this to a case worker who can look at your actual pay stubs and make the right call.",

  "confidence_breakdown": {
    "overall": 0.40,
    "tier": "low",
    "requires_review": true,
    "penalties": [
      { "name": "contradiction_penalty", "weighted_contribution": -0.10,
        "explanation": "1 contradiction(s) detected: ['annual_income ($22,000) vs monthly_income×12 ($30,000) differ by 36%']" }
    ],
    "why_not_higher": "evidence_quality: 65% · 1 contradiction(s) detected"
  },

  "suggested_next_steps": [
    "Send a recent pay stub or last year's tax return so we can confirm income.",
    "A case worker will reach out within 24 hours to confirm details.",
    "If you have multiple income sources (gig work, side jobs), list them — that helps the case worker."
  ]
}
```

---

## Audit record (corresponds to Example 1)

```json
{
  "audit_id": "5c7d-...",
  "decision_id": "8e3f-...",
  "event_kind": "eligibility_evaluated",
  "citizen_id": "c_42",
  "benefit_id": "benefit_snap",
  "program_code": "SNAP",

  "citizen_profile_snapshot": { /* full profile at decision time */ },
  "rules_snapshot": [ /* full RuleSpec list with versions */ ],

  "verdict": "eligible",
  "eligible": true,
  "confidence": 0.94,
  "rules_matched": [ /* RuleHit serialization */ ],
  "rules_failed": [],
  "assumptions_made": [ { "field": "asset_value", "assumed_value": 0.0, ... } ],
  "missing_information": [],
  "reasoning": "Based on your household income...",
  "citations": [
    { "rule_code": "SNAP_GROSS_INCOME", "citation": "7 CFR 273.9(a)" }
  ],
  "confidence_breakdown": { /* full ConfidenceBreakdown */ },

  "engine_version": "1.0.0",
  "rule_engine_version": "1.0.0",
  "ai_model": "gpt-4.1",
  "duration_ms": 1247,

  "triggered_by": "orchestrator",
  "correlation_id": "corr-...",
  "parent_audit_id": null,

  "created_at": "2024-06-16T14:32:09Z",
  "checksum": "a4f8c2b6e1d9...64-hex SHA-256"
}
```

### Replay
```python
viewer = AuditViewer(backend=backend)
inputs = await viewer.replay_inputs("5c7d-...")
# inputs contains: citizen_profile, rules, engine_version, ai_model, decision_id
# Re-running EligibilityEngine.evaluate(**inputs) reproduces the verdict
# (modulo LLM nondeterminism — but the rule outcomes and confidence are deterministic)

# Tamper-detect:
view = await viewer.render("5c7d-...")
assert view.integrity_verified is True
```

### Diff between two evaluations
```python
diff = await viewer.diff(earlier_audit_id="...", later_audit_id="...")
# AuditDiff:
#   verdict_changed: True / False
#   confidence_delta: +0.13
#   profile_fields_changed: ["annual_income", "household_size"]
#   rules_now_passing: ["SNAP_GROSS_INCOME"]
#   rules_now_failing: []
```
