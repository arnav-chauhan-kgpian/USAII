# Application Copilot

> **The moment that should feel magical.** After eligibility, this layer turns paperwork from a wall into a guided assist.

What the citizen experiences:
- They drag a pay stub onto the screen → the AI reads it, extracts income, autofills the form
- They take a blurry photo → they're told to retake it before it wastes their case worker's time
- Their tax return says $44k but they said $28k → the AI catches it before submission, not the agency
- They miss the 60-day renewal window → no, they don't, because reminders fire at 60/30/14/7 days

## Architecture

```
        ┌────────────────────────────────────────────────────────────────┐
        │                  ApplicationCopilot (orchestrator)              │
        └─┬────────────────┬───────────────────┬───────────────────┬───┬─┘
          │                │                   │                   │   │
          ▼                ▼                   ▼                   ▼   ▼
   QualityValidator    DocumentOCR        DocumentVerifier   FormFiller TimelineEngine
   (pre-OCR gates)     ┌──────────────┐  ┌──────────────┐  ┌────────┐ ┌────────────┐
                       │ classify     │  │ expired?     │  │ never  │ │ stages     │
                       │ extract_text │  │ blurry?      │  │ autofill SSN/sig    │
                       │ field_extract│  │ mismatch?    │  │ confidence-aware    │
                       │ confidence   │  │ duplicate?   │  └────────┘ │ renewals    │
                       └──────────────┘  │ window?      │             └────────────┘
                                         └──────────────┘
                                                │
                                                ▼
                                       ContradictionDetector
                                       ┌──────────────────┐
                                       │ profile vs docs  │
                                       │ numeric / string │
                                       │ / fuzzy / date   │
                                       └──────────────────┘
                                                │
                       ┌────────────────────────┼───────────────────────┐
                       ▼                        ▼                       ▼
              ChecklistGenerator        ApplicationTimeline           AICoach
              (NextBestAction)         (renewals + reminders)   (4 tip categories)
```

## Package layout
```
src/application/
├── schemas/                  # Pydantic models for every output
├── ocr/
│   ├── document_ocr.py       # GPT-4.1 Vision orchestrator
│   ├── classifier.py         # Document type detection
│   ├── field_extractor.py    # Per-doc-type field extraction
│   └── prompts.py            # System prompts (never-fabricate discipline)
├── documents/
│   ├── verifier.py           # 6 verification checks
│   └── contradiction_detector.py
├── forms/
│   ├── form_filler.py        # Safety-first autofill engine
│   └── form_templates.py     # SNAP, Medicaid, SSI templates
├── copilot/
│   ├── application_copilot.py  # Top-level orchestrator
│   ├── checklist_generator.py  # Document checklist + next-best-actions
│   └── ai_coach.py             # 4-category personalized advice
├── timeline/
│   └── timeline_engine.py    # Lifecycle stages + renewal reminders
└── validators/
    └── quality_validator.py  # Pre-OCR cheap checks
```

## Supported document types

| Type | Extracted fields | Verifier checks |
|---|---|---|
| Driver's License | name, DOB, doc#, address, expiry | EXPIRED, EXPIRES_SOON |
| Passport | name, DOB, doc#, expiry, country | EXPIRED |
| State ID | name, DOB, doc#, address, expiry | EXPIRED |
| Tax Return | AGI, total income, filing status, year | window |
| Pay Stub | employer, gross/net, period | OUTSIDE_WINDOW (30 days) |
| Bank Statement | bank, account_last4, balance | OUTSIDE_WINDOW (60 days), MISSING_PAGES |
| Social Security Card | name, ssn_last4 (never full) | — |
| Birth Certificate | name, DOB, gender, authority | — |
| Utility Bill | name, address, issue_date | OUTSIDE_WINDOW (60 days) |
| Veteran ID | name, branch, doc#, service dates | EXPIRED |
| Student ID | name, school | EXPIRED |
| Proof of Residence | name, address | OUTSIDE_WINDOW |
| Lease Agreement | name, address, term dates | MISSING_PAGES |
| Mortgage Statement | name, address, balance | MISSING_PAGES |

## OCR Module

Three layered classes:
- **DocumentClassifier** — GPT-4.1 Vision identifies type with confidence + up to 3 alternatives. Returns `matches_expected` so the UX can prompt "you said utility bill but this looks like a lease."
- **FieldExtractor** — type-aware structured extraction. SSN extraction is hard-limited to last 4 digits.
- **DocumentOCR** — orchestrator. Runs classify + OCR in parallel, scores per-doc confidence by combining OCR + classification + field-level signals.

System prompts enforce three rules: never fabricate, preserve verbatim text, honest confidence.

## Verifier — six checks

| Check | Code | Severity | Example |
|---|---|---|---|
| Quality | BLURRY / LOW_QUALITY | blocking / warning | OCR confidence < 0.40 → blocking |
| Type match | TYPE_MISMATCH | warning | Said "utility bill", got "lease agreement" |
| Expired | EXPIRED / EXPIRES_SOON | blocking / warning | License expired 30 days ago |
| Outside window | OUTSIDE_WINDOW | blocking | Pay stub > 30 days old |
| Missing pages | MISSING_PAGES | warning | Tax return uploaded as one page |
| Duplicate | DUPLICATE | warning | Same SHA-256 already in registry |

## Contradiction Detector — 4 comparators

| Comparator | Use case | Threshold |
|---|---|---|
| `numeric_pct` | Income, balances | 10% tolerance, 25% blocking |
| `string_exact` | ZIP, state | Case/whitespace-insensitive |
| `string_fuzzy` | Names (typos, marriage) | Levenshtein ratio ≥ 0.80 |
| `date_exact` | DOB, dates | Any difference → blocking |

12 cross-walks built in (profile field → document field per doc type).

## FormFiller — safety guarantees

| Field type | Never autofilled? |
|---|---|
| `ssn`, `social_security_number` | ✅ |
| `signature`, `esignature` | ✅ |
| `pin`, `passcode`, `password` | ✅ |
| `bank_account_number`, `routing` | ✅ |
| `credit_card`, `cvv` | ✅ |

Every autofilled field carries `value`, `confidence`, `source`, `needs_review`. Sources are typed: `profile` / `document:<doc_id>` / `inferred` / `blank`. Templates ship for SNAP, Medicaid, SSI.

## Timeline Engine — 12 stages + renewals

Stages: `eligibility_confirmed → documents_gathering → application_started → ready_to_submit → submitted → under_review → (additional_info_needed) → approved/denied → renewal_due → renewal_completed`

Renewal reminders fire at 60, 30, 14, 7 days before due date. Program-specific cadences:
- SNAP: 6 months
- Medicaid / CHIP / Pell / CCDF: 12 months
- Section 8: 12 months
- SSI / VA Health: continuous (no renewal)
- UI: weekly certification

## AICoach — 4 tip categories

| Category | What it surfaces |
|---|---|
| `upload` | Next pending blocking docs (top 3) |
| `fix` | Rejected/expired docs + contradictions to resolve |
| `mistake_warning` | Program-specific common mistakes (e.g. gross vs net) |
| `approval_tip` | Approval-likelihood boosters (e.g. expedited SNAP if income < $150) |

Generates a `headline` and `encouragement` sized to current progress.

## Responsible AI guarantees

| Principle | How it's enforced |
|---|---|
| Never fabricate extracted fields | System prompt + structured Pydantic schema + per-field confidence |
| Always provide OCR confidence | Per-field + per-doc + composite; surfaced to UI |
| Always allow human correction | `needs_review` flagged; alternative document types listed |
| Never autofill sensitive fields | Hard blacklist + field-type check + AutofillReport audit trail |
| Surface contradictions BEFORE submission | ContradictionDetector runs in `build_state()` |
| Honest tier classification | Verification status maps directly to UI badges (verified / needs_review / rejected / expired / duplicate / low_quality) |

## End-to-end example

```python
copilot = ApplicationCopilot()

# Step 1: process an upload
upload = DocumentUpload(citizen_id="c_42", expected_document_type=DocumentType.PAY_STUB, ...)
result = await copilot.process_document(upload=upload, file_bytes=image)
# → extraction.extracted.income_gross = 1166.67 (confidence 0.93)
# → verification.status = VERIFIED

# Step 2: assemble the full UI state
state = copilot.build_state(
    citizen_profile=jane,
    program_code="SNAP", benefit_id="b_snap",
    required_document_types=["government_id", "proof_of_income", "utility_bill"],
    extractions=[result.extraction],
    verifications=[result.verification],
)
# state.checklist           — 1/3 verified, 2 blocking remaining
# state.filled_form         — SNAP form 60% filled, SSN+signature blank
# state.timeline            — DOCUMENTS_GATHERING (25% progress)
# state.coach_advice        — "Upload your utility bill (2 minutes)"
# state.contradictions      — []
```

See [`examples/application_copilot_examples.md`](../../examples/application_copilot_examples.md) for 7 full workflow walkthroughs.
