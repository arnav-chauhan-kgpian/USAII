# Application Copilot — Example Workflows

End-to-end walkthroughs that show what the citizen experiences.

---

## Workflow 1 — Document upload, OCR, verify, autofill

### Step 1 — citizen uploads a pay stub
```python
upload = DocumentUpload(
    citizen_id="c_42", expected_document_type=DocumentType.PAY_STUB,
    storage_path="/uploads/paystub_jan2025.jpg",
    original_filename="paystub_jan2025.jpg",
    file_size_bytes=890_240, mime_type="image/jpeg",
    sha256_hex="9f3...8a", page_count=1,
)
result = await copilot.process_document(upload=upload, file_bytes=image_bytes)
```

### Step 2 — automatic pipeline runs
```
[1] QualityValidator     ✓ no issues (size OK, MIME OK)
[2] DocumentOCR.process()
    ├── extract_text       ✓ "ACME CORP\nPay Period: 12/16 – 12/31...\nGross: $1,166.67..."
    ├── classify_document  ✓ pay_stub (confidence 0.95)
    └── extract_fields     ✓ {full_name: "Jane Doe", employer_name: "Acme Corp",
                              income_gross: 1166.67, income_period: "biweekly", ...}
[3] DocumentVerifier.verify()
    ├── quality            ✓ OCR confidence 0.91 (high)
    ├── type_mismatch      ✓ expected=PAY_STUB, detected=PAY_STUB
    ├── expired            n/a (pay stubs don't expire)
    ├── outside_window     ✓ 5 days old (≤30 day window)
    ├── missing_pages      n/a
    └── duplicate          ✓ no prior matching hash
```

### Step 3 — result
```json
{
  "document_id": "doc_abc123",
  "accepted": true,
  "quality_issues": [],
  "extraction": {
    "classification": { "detected_type": "pay_stub", "confidence": 0.95 },
    "extracted": {
      "full_name": "Jane Doe", "first_name": "Jane", "last_name": "Doe",
      "employer_name": "Acme Corp", "income_gross": 1166.67, "income_net": 892.34,
      "income_period": "biweekly", "issue_date": "2025-01-15"
    },
    "overall_confidence": 0.91,
    "extraction_duration_ms": 1842
  },
  "verification": {
    "status": "verified", "is_acceptable": true, "quality_score": 0.91, "findings": []
  },
  "next_action": null
}
```

---

## Workflow 2 — Contradiction detected (citizen vs tax return)

```python
citizen.annual_income = 28_000             # what Jane said in intake
tax_return.adjusted_gross_income = 44_000  # what the document shows

contradictions = detector.detect(citizen, [tax_return_extraction])
```

```json
[
  {
    "field": "annual_income",
    "citizen_provided": 28000.0,
    "document_says": 44000.0,
    "document_id": "doc_tax_2024",
    "document_type": "tax_return",
    "severity": "blocking",
    "delta_pct": 0.3636,
    "impact_on_eligibility": "high",
    "description": "You reported annual_income=$28,000, but the tax return shows $44,000 (36% difference).",
    "suggested_resolution": "Please confirm: is the figure on the document correct, or has your situation changed since then? If both are valid, explain the difference (e.g. job loss, bonus)."
  }
]
```

This drops Jane's confidence below 0.70 and the AI Coach surfaces a **fix-priority tip** asking her to resolve.

---

## Workflow 3 — Form autofill (SNAP)

```python
template = get_form_template("SNAP")
filled_form, report = filler.fill(
    sections=template,
    citizen_profile=jane,
    extractions=[paystub_extraction, drivers_license_extraction],
    program_code="SNAP", benefit_id="b_snap",
)
```

### Filled form (excerpt)
| Field | Value | Source | Confidence | needs_review |
|---|---|---|---|---|
| `first_name` | "Jane" | profile | 0.95 | false |
| `last_name`  | "Doe" | profile | 0.95 | false |
| `date_of_birth` | 1990-03-15 | profile | 0.95 | false |
| **`ssn`** | **`null`** | **blank** | **n/a** | **true** — Sensitive field — must be entered by citizen |
| `address_line_1` | "123 Main St" | profile | 0.95 | false |
| `city` | "Los Angeles" | profile | 0.95 | false |
| `state` | "CA" | profile | 0.95 | false |
| `monthly_gross_income` | 2333.33 | profile | 0.95 | false |
| `employer_name` | "Acme Corp" | document:doc_abc123 | 0.93 | false |
| **`signature`** | **`null`** | **blank** | **n/a** | **true** — Sensitive field |

### Autofill report
```json
{
  "form_id": "form_x9k2",
  "autofilled_count": 18,
  "blanked_sensitive_count": 2,
  "sensitive_skipped_field_ids": ["ssn", "signature"],
  "warnings": [
    "2 sensitive field(s) intentionally left blank for citizen to fill in."
  ]
}
```

---

## Workflow 4 — Checklist + Next-best-action

Jane has uploaded ID + pay stub. Still missing: utility bill and bank statement.

```json
{
  "checklist_id": "chk_a1b2c3",
  "program_code": "SNAP",
  "completion_pct": 50.0,
  "verified_items": 2, "pending_items": 2, "blocking_items_remaining": 2,
  "ready_to_submit": false,

  "items": [
    {"item_id": "item_government_id", "label": "Government-issued ID", "status": "verified", "priority": 1},
    {"item_id": "item_proof_of_income", "label": "Proof of Income", "status": "verified", "priority": 2},
    {"item_id": "item_utility_bill", "label": "Utility Bill", "status": "pending", "priority": 3,
     "examples": ["Electric, gas, or water bill (last 60 days)"], "estimated_minutes": 2},
    {"item_id": "item_bank_statement", "label": "Bank Statement", "status": "pending", "priority": 4,
     "examples": ["Most recent statement (last 30 days), all pages"], "estimated_minutes": 5}
  ],

  "next_actions": [
    {
      "action_id": "upload_utility_bill",
      "title": "Upload your Utility Bill",
      "rationale": "Required to apply for SNAP.",
      "cta_label": "Upload now",
      "cta_route": "/documents?type=utility_bill",
      "priority": 1, "estimated_minutes": 2,
      "blocking": true
    },
    {
      "action_id": "upload_bank_statement",
      "title": "Upload your Bank Statement",
      "rationale": "Required to apply for SNAP.",
      "cta_label": "Upload now",
      "cta_route": "/documents?type=bank_statement",
      "priority": 2, "estimated_minutes": 5,
      "blocking": true
    }
  ]
}
```

---

## Workflow 5 — Timeline progression

```python
timeline = engine.initialize(benefit_id="b_snap", program_code="SNAP")
# current_stage = ELIGIBILITY_CONFIRMED, progress = 10%

timeline = engine.transition(timeline, TimelineStage.DOCUMENTS_GATHERING)
# current_stage = DOCUMENTS_GATHERING, progress = 25%

# ... Jane uploads all required docs ...
timeline = engine.transition(timeline, TimelineStage.READY_TO_SUBMIT)
# current_stage = READY_TO_SUBMIT, progress = 55%

timeline = engine.transition(timeline, TimelineStage.SUBMITTED, actor="citizen")
# current_stage = SUBMITTED, progress = 65%
# actual_submission_at = 2025-01-20T14:30:00Z
# estimated_decision_at = 2025-02-19T14:30:00Z  (SNAP = 30 days)

timeline = engine.transition(timeline, TimelineStage.APPROVED, actor="case_worker")
# current_stage = APPROVED, progress = 100%
# next_renewal_date = 2025-07-19 (SNAP biannual)
# renewal_reminders = [
#   {days_before: 60, remind_at: 2025-05-20T00:00:00Z, message: "...renew in 60 days..."},
#   {days_before: 30, remind_at: 2025-06-19T00:00:00Z, ...},
#   {days_before: 14, remind_at: 2025-07-05T00:00:00Z, ...},
#   {days_before: 7,  remind_at: 2025-07-12T00:00:00Z, ...},
# ]
```

---

## Workflow 6 — AI Coach

```json
{
  "advice_id": "advice_zh8j",
  "program_code": "SNAP",
  "headline": "Just one more document and you're ready to submit SNAP.",
  "encouragement": "You're 75% done — you've got this.",

  "what_to_upload_next": [
    {
      "tip_id": "upload_utility_bill",
      "category": "upload",
      "title": "Upload your Utility Bill",
      "body": "Acceptable: Electric, gas, or water bill (last 60 days). Takes about 2 minutes.",
      "priority": 1,
      "cta_label": "Upload now",
      "cta_route": "/documents?type=utility_bill"
    }
  ],

  "what_to_fix": [],

  "common_mistakes_to_avoid": [
    {
      "tip_id": "mistake_SNAP_0",
      "category": "mistake_warning",
      "title": "Mixing gross vs net income",
      "body": "Report your GROSS (before-tax) income, not your take-home pay. The agency calculates deductions separately."
    },
    {
      "tip_id": "mistake_SNAP_1",
      "title": "Not including everyone in household",
      "body": "Include everyone who buys and prepares food with you — even adult children or roommates who share groceries."
    }
  ],

  "approval_tips": [
    {
      "tip_id": "approval_SNAP_0",
      "category": "approval_tip",
      "title": "Apply for expedited service",
      "body": "If you have less than $150 in income or less than rent+utilities, request expedited SNAP — benefits within 7 days."
    }
  ]
}
```

---

## Workflow 7 — Renewal reminder lifecycle

60 days before Jane's renewal date, a notification fires:

> "Your SNAP benefits need to be renewed in 60 days (by 2025-07-19). Don't let your coverage lapse."

The notification surfaces a CTA route `/applications/renew` that starts a fresh ApplicationCopilot flow — but pre-loaded with Jane's prior documents (allowing her to confirm what's still valid and re-upload only what's expired).
