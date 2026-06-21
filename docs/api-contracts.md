# API Contracts

Base URL: `POST /api/v1`
Authentication: `Bearer <JWT>` in `Authorization` header
Content-Type: `application/json`

---

## Authentication

### POST `/auth/register`
```json
// Request
{
  "email": "jane@example.com",
  "password": "SecurePass123!",
  "role": "citizen"
}

// Response 201
{
  "id": "uuid",
  "email": "jane@example.com",
  "role": "citizen",
  "created_at": "2024-01-01T00:00:00Z"
}
```

### POST `/auth/login`
```json
// Request
{
  "email": "jane@example.com",
  "password": "SecurePass123!"
}

// Response 200
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 900,
  "user": {
    "id": "uuid",
    "email": "jane@example.com",
    "role": "citizen"
  }
}
```

### POST `/auth/refresh`
```json
// Request
{ "refresh_token": "eyJ..." }

// Response 200
{ "access_token": "eyJ...", "expires_in": 900 }
```

---

## Citizen Profiles

### GET `/citizens/me`
```json
// Response 200
{
  "id": "uuid",
  "user_id": "uuid",
  "first_name": "Jane",
  "last_name": "Doe",
  "date_of_birth": "1985-03-15",
  "household_size": 3,
  "annual_income": 28000.00,
  "income_type": "employed",
  "is_veteran": false,
  "is_disabled": false,
  "citizenship_status": "us_citizen",
  "housing_status": "rented",
  "state_of_residence": "CA",
  "zip_code": "90210",
  "profile_completeness_pct": 75,
  "additional_info": {},
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z"
}
```

### PATCH `/citizens/me`
```json
// Request (partial update)
{
  "household_size": 4,
  "annual_income": 32000.00,
  "additional_info": {
    "recent_job_loss": true,
    "months_unemployed": 2
  }
}

// Response 200 — updated profile
```

---

## Conversations

### POST `/conversations`
```json
// Request
{}

// Response 201
{
  "id": "uuid",
  "citizen_id": "uuid",
  "status": "active",
  "current_phase": "intake",
  "message_count": 0,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### POST `/conversations/{id}/messages`
```json
// Request
{
  "content": "I lost my job two months ago and have 2 kids.",
  "role": "user"
}

// Response 200 (SSE stream)
// Content-Type: text/event-stream
// 
// data: {"type": "token", "content": "I"}
// data: {"type": "token", "content": " understand"}
// ...
// data: {
//   "type": "complete",
//   "message": {
//     "id": "uuid",
//     "role": "assistant",
//     "content": "I understand you've recently lost your job...",
//     "intent": "intake",
//     "confidence_score": 0.92
//   },
//   "state_delta": {
//     "profile_updates": { "income_type": "unemployed", "number_of_children": 2 },
//     "current_phase": "intake"
//   },
//   "escalation": null
// }
```

### GET `/conversations/{id}/messages`
```json
// Response 200
{
  "messages": [
    {
      "id": "uuid",
      "role": "user",
      "content": "I lost my job...",
      "sequence_number": 1,
      "created_at": "2024-01-01T00:00:00Z"
    },
    {
      "id": "uuid",
      "role": "assistant",
      "content": "I understand...",
      "intent": "intake",
      "confidence_score": 0.92,
      "sequence_number": 2,
      "created_at": "2024-01-01T00:00:01Z"
    }
  ],
  "total": 2,
  "current_phase": "intake"
}
```

---

## Eligibility

### POST `/eligibility/check`
```json
// Request
{
  "citizen_id": "uuid",
  "benefit_ids": ["uuid-snap", "uuid-medicaid"],  // optional; omit to check all
  "conversation_id": "uuid"
}

// Response 200
{
  "results": [
    {
      "benefit_id": "uuid-snap",
      "program_code": "SNAP",
      "program_name": "Supplemental Nutrition Assistance Program",
      "eligible": true,
      "confidence": 0.91,
      "reasoning": "Household income of $28,000/year for 3 people is 95% of FPL, which is below the 130% FPL threshold for SNAP...",
      "rules_applied": [
        {
          "rule_code": "SNAP_INCOME_GROSS",
          "description": "Gross income must be ≤130% FPL",
          "passed": true,
          "actual_value": "95% FPL",
          "threshold": "130% FPL"
        }
      ],
      "missing_info": [],
      "required_documents": ["proof_of_income", "proof_of_residency"],
      "estimated_benefit": "$586/month"
    }
  ],
  "summary": {
    "total_checked": 2,
    "likely_eligible": 2,
    "requires_review": 0,
    "not_eligible": 0
  },
  "checked_at": "2024-01-01T00:00:00Z"
}
```

---

## Applications

### POST `/applications`
```json
// Request
{
  "benefit_id": "uuid",
  "conversation_id": "uuid"
}

// Response 201
{
  "id": "uuid",
  "benefit_id": "uuid",
  "status": "draft",
  "ai_confidence_score": 0.91,
  "draft_data": {
    "form_fields": {
      "applicant_name": "Jane Doe",
      "ssn_last4": "****",
      "household_size": 3,
      "monthly_income": 2333.33
    },
    "field_confidence": {
      "applicant_name": 1.0,
      "household_size": 1.0,
      "monthly_income": 0.85
    }
  },
  "missing_fields": [
    {
      "field": "proof_of_residence",
      "reason": "No utility bill or lease uploaded",
      "blocking": true
    }
  ]
}
```

### POST `/applications/{id}/submit`
```json
// Request
{
  "final_review_confirmed": true
}

// Response 200
{
  "id": "uuid",
  "status": "submitted",
  "external_reference_id": "SNAP-2024-CA-001234",
  "submitted_at": "2024-01-01T00:00:00Z",
  "message": "Your SNAP application has been submitted. Reference: SNAP-2024-CA-001234"
}
```

### GET `/applications`
```json
// Response 200
{
  "applications": [
    {
      "id": "uuid",
      "program_code": "SNAP",
      "program_name": "Supplemental Nutrition Assistance Program",
      "status": "submitted",
      "submitted_at": "2024-01-01T00:00:00Z",
      "decision": null,
      "ai_confidence_score": 0.91
    }
  ],
  "total": 1
}
```

---

## Documents

### POST `/documents`
```
// Content-Type: multipart/form-data
// Fields:
//   file: <binary>
//   document_type: "proof_of_income"
//   application_id: "uuid" (optional)
```
```json
// Response 201
{
  "id": "uuid",
  "document_type": "proof_of_income",
  "original_filename": "paystub_jan2024.pdf",
  "status": "processing",
  "created_at": "2024-01-01T00:00:00Z"
}
```

### GET `/documents/{id}`
```json
// Response 200
{
  "id": "uuid",
  "document_type": "proof_of_income",
  "status": "verified",
  "extracted_fields": {
    "employer_name": "Acme Corp",
    "pay_period": "2024-01-01 to 2024-01-15",
    "gross_income": 1166.67
  },
  "extraction_confidence": 0.96,
  "validation_flags": [],
  "expiry_date": null,
  "is_expired": false
}
```

---

## Human Reviews (Case Worker)

### GET `/reviews?status=pending`
```json
// Response 200
{
  "reviews": [
    {
      "id": "uuid",
      "citizen": {
        "id": "uuid",
        "name": "Jane Doe",
        "state": "CA"
      },
      "review_type": "eligibility",
      "priority": "high",
      "escalation_reason": "AI confidence 0.58 — income from mixed sources",
      "ai_confidence_at_escalation": 0.58,
      "ai_context": {
        "eligibility_result": {...},
        "rules_applied": [...],
        "uncertainty_factors": [...]
      },
      "sla_deadline": "2024-01-02T00:00:00Z",
      "hours_remaining": 18.5,
      "sla_status": "ok",
      "created_at": "2024-01-01T06:00:00Z"
    }
  ],
  "total": 1,
  "pending_count": 1,
  "urgent_count": 0
}
```

### POST `/reviews/{id}/decision`
```json
// Request
{
  "decision": "approved",
  "reviewer_notes": "Verified income from multiple sources. Total monthly income confirmed at $2,100. Eligible under SNAP.",
  "modified_data": null
}

// Response 200
{
  "id": "uuid",
  "status": "completed",
  "decision": "approved",
  "completed_at": "2024-01-01T12:00:00Z"
}
```

---

## Benefits Catalog

### GET `/benefits`
```json
// Response 200
{
  "benefits": [
    {
      "id": "uuid",
      "program_code": "SNAP",
      "program_name": "Supplemental Nutrition Assistance Program",
      "agency": "USDA",
      "level": "federal",
      "description": "...",
      "eligibility_summary": "...",
      "required_documents": ["proof_of_income", "proof_of_residency"],
      "is_active": true
    }
  ],
  "total": 50
}
```

---

## Error Response Format

All errors follow RFC 7807 Problem Details:

```json
{
  "type": "https://sentinel.ai/errors/validation-error",
  "title": "Validation Error",
  "status": 422,
  "detail": "household_size must be between 1 and 20",
  "instance": "/api/v1/citizens/me",
  "errors": [
    {
      "field": "household_size",
      "message": "Value must be between 1 and 20",
      "code": "RANGE_ERROR"
    }
  ],
  "request_id": "uuid"
}
```

### Error Codes

| HTTP Status | Code | Description |
|---|---|---|
| 400 | `BAD_REQUEST` | Malformed request |
| 401 | `UNAUTHORIZED` | Missing or invalid token |
| 403 | `FORBIDDEN` | Insufficient role/permissions |
| 404 | `NOT_FOUND` | Resource not found |
| 409 | `CONFLICT` | Duplicate resource |
| 422 | `VALIDATION_ERROR` | Request body validation failed |
| 429 | `RATE_LIMITED` | Too many requests |
| 500 | `INTERNAL_ERROR` | Server error |
| 503 | `AI_UNAVAILABLE` | GPT-4.1 timeout/unavailable |
