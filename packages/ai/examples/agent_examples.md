# Agent Example Inputs & Outputs

End-to-end examples for each of the 6 agents. Use these as ground truth for what the
system should produce in golden-path scenarios.

---

## AGENT 1 — Intake Agent

### Input
```python
user_message = "I lost my job 2 months ago and I have 2 kids in California."
current_profile = CitizenProfile()  # empty
recent_history = []
```

### Output
```json
{
  "message_to_citizen": "I'm sorry to hear about the job loss — that's a tough situation. To find what you might qualify for, can I ask how old you are?",
  "profile_delta": {
    "state_of_residence": "CA",
    "number_of_children": 2,
    "income_type": "unemployed",
    "extraction_confidence": 0.92,
    "raw_user_quotes": {
      "number_of_children": "I have 2 kids",
      "income_type": "I lost my job 2 months ago"
    }
  },
  "next_question_intent": "age",
  "detected_contradictions": [],
  "intake_complete": false,
  "rationale": "Captured state, child count, and unemployment status. Age and income amount are highest-priority remaining gaps."
}
```

---

## AGENT 2 — Eligibility Agent

### Input
```python
citizen_profile = CitizenProfile(
    state_of_residence="CA",
    household_size=3,
    annual_income=28000.0,
    income_type=IncomeType.UNEMPLOYED,
    citizenship_status=CitizenshipStatus.US_CITIZEN,
    age=34,
    number_of_children=2,
)
candidate_programs = [{"program_code": "SNAP", ...}, {"program_code": "MEDICAID", ...}]
retrieved_rules = { "SNAP": [...], "MEDICAID": [...] }
```

### Output (abbreviated)
```json
{
  "results": [
    {
      "benefit_id": "b_snap_001",
      "program_code": "SNAP",
      "decision": "eligible",
      "eligible": true,
      "confidence": 0.94,
      "rules_evaluated": [
        {"rule_code": "SNAP_GROSS_INCOME", "passed": true, "actual_value": "108% FPL", "threshold": "130% FPL", "citation": "7 CFR 273.9(a)"},
        {"rule_code": "SNAP_CITIZENSHIP", "passed": true, "actual_value": "US Citizen", "threshold": "Qualified", "citation": "7 CFR 273.4"}
      ],
      "one_line_summary": "Likely eligible for SNAP — about $586/month.",
      "estimated_monthly_benefit_usd": 586.0,
      "required_documents": ["proof_of_income", "government_id", "utility_bill"]
    },
    {
      "benefit_id": "b_medicaid_001",
      "program_code": "MEDICAID",
      "decision": "eligible",
      "eligible": true,
      "confidence": 0.89,
      "estimated_monthly_benefit_usd": null
    }
  ],
  "overall_confidence": 0.915,
  "programs_eligible_count": 2,
  "requires_human_review": false
}
```

---

## AGENT 3 — Prioritization Agent

### Input
Eligible results from Eligibility Agent + citizen profile.

### Output
```json
{
  "rankings": [
    {
      "benefit_id": "b_snap_001",
      "program_code": "SNAP",
      "financial_impact_score": 0.85,
      "urgency_score": 0.90,
      "ease_of_application": 0.80,
      "citizen_goal_alignment": 0.95,
      "approval_likelihood": 0.94,
      "composite_score": 0.876,
      "rank": 1,
      "why_this_rank": "Highest immediate impact: $586/month in food benefits within 30 days, online application takes 15 minutes.",
      "top_factors": ["citizen_goal_alignment", "urgency_score", "financial_impact_score"]
    },
    {
      "program_code": "MEDICAID",
      "composite_score": 0.821,
      "rank": 2,
      "why_this_rank": "Free comprehensive health coverage — protects against catastrophic costs.",
      "top_factors": ["financial_impact_score", "approval_likelihood"]
    }
  ],
  "top_recommendation": { "program_code": "SNAP", "rank": 1 },
  "overall_strategy": "Start with SNAP — you can apply today and get up to $586/month within 30 days. Then we'll set up Medicaid for free health coverage for you and your kids.",
  "total_estimated_annual_value_usd": 7032.0
}
```

---

## AGENT 4 — Explainability Agent

### Input
A single EligibilityResult + citizen profile.

### Output (SNAP example)
```json
{
  "program_code": "SNAP",
  "program_name": "Supplemental Nutrition Assistance Program",
  "decision_summary": "You likely qualify for SNAP food benefits with high confidence.",
  "why_eligible": [
    "Your household income of $28,000/year for 3 people is at 108% of the Federal Poverty Level — under the 130% SNAP limit.",
    "You're a US citizen, which meets the citizenship requirement.",
    "Your assets are below the $2,750 resource limit."
  ],
  "why_not_eligible": [],
  "rules_matched": [
    {"description": "Gross income ≤ 130% FPL", "citation": "7 CFR 273.9(a)", "actual": "108%", "threshold": "130%", "reason": "Income within limit"},
    {"description": "US citizen or qualified non-citizen", "citation": "7 CFR 273.4", "actual": "US Citizen", "threshold": "Qualified", "reason": "Citizen requirement met"}
  ],
  "rules_failed": [],
  "missing_information": [],
  "overall_confidence": 0.94,
  "confidence_factors": {
    "income_verified": 0.4,
    "citizenship_clear": 0.3,
    "household_composition_clear": 0.24
  },
  "why_confidence_low": null,
  "reasoning_trace": [
    {"step": 1, "thought": "Computed FPL ratio for 3-person household in CA.", "evidence": "$28,000 / $25,820 FPL = 108%", "weight": 0.4},
    {"step": 2, "thought": "Checked SNAP gross income threshold.", "evidence": "108% < 130% (7 CFR 273.9(a))", "weight": 0.35},
    {"step": 3, "thought": "Verified citizenship requirement.", "evidence": "Citizen reported US citizenship", "weight": 0.15},
    {"step": 4, "thought": "Estimated benefit using Thrifty Food Plan.", "evidence": "Max allotment $766 - 30% net income contribution", "weight": 0.1}
  ],
  "suggested_followups": [
    "Have you applied for SNAP before?",
    "Do you have any disabled or elderly household members? (Could increase your benefit amount)"
  ]
}
```

---

## AGENT 5 — Application Copilot Agent

### Output
```json
{
  "benefit_id": "b_snap_001",
  "program_code": "SNAP",
  "program_name": "SNAP Food Benefits",
  "status": "incomplete",
  "completion_pct": 65.0,
  "blocking_gap_count": 1,
  "warning_gap_count": 0,
  "document_requirements": [
    {"document_type": "proof_of_income", "label": "Last 30 days of pay stubs OR unemployment benefit letter", "status": "missing", "blocking": true, "why_needed": "Required to verify your income for eligibility."},
    {"document_type": "government_id", "label": "Driver's license, state ID, or passport", "status": "verified", "blocking": true},
    {"document_type": "utility_bill", "label": "Recent utility bill (last 60 days)", "status": "verified", "blocking": true, "expiry_window_days": 60}
  ],
  "form_sections": [
    {"section_id": "applicant_info", "section_title": "Applicant Information", "fields": {"first_name": "Jane", "last_name": "Doe", "dob": "1990-03-15", "ssn": ""}, "field_confidence": {"first_name": 1.0, "last_name": 1.0, "dob": 0.95, "ssn": 0.0}, "needs_review": true, "review_reason": "SSN must be entered by citizen — never auto-filled."},
    {"section_id": "household", "section_title": "Household Composition", "fields": {"household_size": "3", "children_under_18": "2"}}
  ],
  "gaps": [
    {"gap_type": "document", "field_or_doc": "proof_of_income", "severity": "blocking", "fix_action": "Upload your most recent pay stub or unemployment benefit letter.", "estimated_minutes_to_fix": 3}
  ],
  "next_actions": [
    {"action_id": "upload_income", "title": "Upload proof of income", "description": "Required document still needed.", "cta_label": "Upload now", "cta_route": "/documents?type=proof_of_income", "priority": 1, "estimated_minutes": 3, "icon_hint": "Upload"},
    {"action_id": "enter_ssn", "title": "Enter your SSN", "description": "We don't auto-fill SSNs for security.", "cta_label": "Add SSN", "cta_route": "/applications/snap/identity", "priority": 2, "estimated_minutes": 1, "icon_hint": "Shield"}
  ],
  "ready_to_submit": false,
  "estimated_processing_days": 30
}
```

---

## AGENT 6 — Escalation Agent

### Input (borderline Medicaid case)
```python
borderline_eligibility_result = EligibilityResult(confidence=0.58, ...)
borderline_profile = CitizenProfile(detected_contradictions=["..."], ...)
```

### Output
```json
{
  "citizen_id": "c_4f7b",
  "benefit_id": "b_medicaid_001",
  "program_code": "MEDICAID",
  "reasons": ["low_confidence", "conflicting_information"],
  "priority": "high",
  "sla_hours": 12,
  "ai_confidence": 0.58,
  "eligibility_decision": "partially_eligible",
  "evidence_for_eligibility": [
    {"type": "profile_field", "description": "Household income reported", "value": "$22,000", "source": "citizen_self_reported", "confidence": 0.6, "supports_eligibility": true}
  ],
  "evidence_against_eligibility": [
    {"type": "document", "description": "Pay stub YTD through October", "value": "$30,000", "source": "doc_3f9", "confidence": 0.94, "supports_eligibility": false}
  ],
  "conflicting_data_points": [
    "Citizen reported $22,000 annual income but uploaded pay stub shows $30,000 YTD by October — would project to ~$36,000 annualized."
  ],
  "suggested_decision": {
    "recommendation": "request_more_info",
    "confidence": 0.75,
    "rationale": "Income discrepancy is significant enough to affect Medicaid eligibility threshold. Citizen may have additional income not captured.",
    "risk_if_wrong": "If we approve at lower income and citizen earns more, they could be terminated from coverage retroactively.",
    "alternative_decisions": [
      {"label": "Approve with 30-day verification window", "rationale": "If pay stub overestimates due to one-time bonus."},
      {"label": "Reject", "rationale": "If pay stub is current annual run-rate."}
    ]
  },
  "questions_for_citizen": [
    "The pay stub you uploaded shows $30,000 year-to-date through October. Is that your current annual run-rate, or was there a one-time bonus included?",
    "Are there other people in your household contributing income that should be counted?",
    "Have you had any income changes in the last 60 days?"
  ],
  "one_paragraph_summary": "Robert, 42, in Texas, applying for Medicaid as a household of 2. The AI assessed him as partially eligible (confidence: 0.58) due to a significant income discrepancy: he reported $22,000 annual but his uploaded pay stub shows $30,000 YTD by October (projecting to ~$36,000). The AI recommends requesting clarification before deciding — specifically whether the pay stub includes a one-time bonus or reflects his current run-rate."
}
```
