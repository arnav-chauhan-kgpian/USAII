# Entity Relationship Diagram

## Complete ERD

```mermaid
erDiagram
    users {
        uuid id PK
        varchar email UK
        varchar password_hash
        varchar role "citizen | case_worker | admin"
        boolean is_active
        boolean is_verified
        varchar mfa_secret "nullable"
        timestamptz created_at
        timestamptz updated_at
        timestamptz last_login_at
    }

    citizen_profiles {
        uuid id PK
        uuid user_id FK
        varchar first_name
        varchar last_name
        date date_of_birth
        varchar ssn_last4
        varchar gender
        varchar marital_status
        integer household_size
        decimal annual_income
        varchar income_type "employed|self_employed|unemployed|disability|retired"
        boolean is_veteran
        boolean is_disabled
        boolean has_children
        boolean is_pregnant
        varchar citizenship_status "citizen|permanent_resident|other"
        varchar housing_status "owned|rented|homeless|other"
        varchar state_of_residence
        varchar zip_code
        jsonb additional_info "flexible extra fields"
        integer profile_completeness_pct
        timestamptz created_at
        timestamptz updated_at
    }

    conversations {
        uuid id PK
        uuid citizen_id FK
        varchar status "active|completed|escalated|archived"
        varchar current_phase "intake|eligibility|documents|filing|review"
        jsonb graph_state "LangGraph checkpoint state"
        integer message_count
        timestamptz created_at
        timestamptz updated_at
        timestamptz completed_at
    }

    messages {
        uuid id PK
        uuid conversation_id FK
        varchar role "user|assistant|system|tool"
        text content
        jsonb metadata "tokens, model, latency, tool_calls"
        varchar intent "intake|eligibility_check|doc_request|filing|escalation|general"
        float confidence_score "nullable"
        boolean requires_review
        timestamptz created_at
    }

    benefits {
        uuid id PK
        varchar program_code UK "SNAP|MEDICAID|SSI|TANF|WIC|CHIP|..."
        varchar program_name
        varchar agency "USDA|HHS|SSA|..."
        varchar level "federal|state|local"
        varchar state_code "nullable — for state-specific"
        text description
        text eligibility_summary
        jsonb required_documents "list of document types"
        varchar application_url
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    benefit_embeddings {
        uuid id PK
        uuid benefit_id FK
        uuid eligibility_rule_id FK "nullable"
        text chunk_text
        vector embedding "1536-dim text-embedding-3-large"
        varchar chunk_type "rule|description|faq|example"
        integer chunk_index
        jsonb metadata "source, section, page"
        timestamptz created_at
    }

    eligibility_rules {
        uuid id PK
        uuid benefit_id FK
        varchar rule_code UK
        varchar rule_type "income|age|citizenship|residency|household|disability|categorical"
        text rule_description
        jsonb rule_logic "structured rule definition (operators, thresholds)"
        float weight "importance weight for scoring"
        boolean is_hard_requirement "false = soft/weighted"
        varchar operator "lte|gte|eq|in|contains"
        decimal threshold_value "nullable"
        varchar threshold_unit "pct_fpl|usd|years|persons"
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    applications {
        uuid id PK
        uuid citizen_id FK
        uuid benefit_id FK
        uuid conversation_id FK "nullable"
        varchar status "draft|incomplete|ready_to_submit|submitted|under_review|approved|rejected|withdrawn"
        jsonb draft_data "prefilled application fields"
        jsonb missing_fields "list of blocking gaps"
        jsonb submitted_data "snapshot at submission"
        float ai_confidence_score
        text ai_reasoning
        varchar external_reference_id "nullable — agency tracking ID"
        timestamptz submitted_at
        timestamptz decided_at
        varchar decision "approved|rejected|pending"
        text decision_reason
        timestamptz created_at
        timestamptz updated_at
    }

    documents {
        uuid id PK
        uuid citizen_id FK
        uuid application_id FK "nullable"
        varchar document_type "id|proof_of_income|tax_return|birth_cert|utility_bill|..."
        varchar original_filename
        varchar storage_path
        varchar storage_url
        bigint file_size_bytes
        varchar mime_type
        varchar status "uploaded|processing|verified|rejected|needs_review|expired"
        jsonb extracted_fields "OCR-extracted structured data"
        jsonb validation_flags "mismatch reasons if any"
        float extraction_confidence
        date expiry_date "nullable"
        timestamptz created_at
        timestamptz updated_at
    }

    human_reviews {
        uuid id PK
        uuid application_id FK "nullable"
        uuid document_id FK "nullable"
        uuid message_id FK "nullable — specific message that triggered escalation"
        uuid assigned_to FK "users — nullable"
        varchar review_type "eligibility|document_verification|application|appeal"
        varchar priority "low|medium|high|urgent"
        varchar status "pending|in_progress|completed|cancelled"
        text escalation_reason
        float ai_confidence_at_escalation
        jsonb ai_context "full AI state snapshot at escalation"
        varchar decision "approved|rejected|modified|returned"
        text reviewer_notes
        jsonb modified_data "if decision=modified"
        timestamptz assigned_at
        timestamptz completed_at
        integer sla_hours
        timestamptz sla_deadline
        timestamptz created_at
        timestamptz updated_at
    }

    audit_logs {
        uuid id PK
        uuid user_id FK "nullable"
        uuid citizen_id FK "nullable"
        uuid conversation_id FK "nullable"
        uuid application_id FK "nullable"
        uuid review_id FK "nullable"
        varchar actor_type "citizen|case_worker|admin|ai_agent|system"
        varchar event_type "message_sent|eligibility_checked|doc_uploaded|app_submitted|review_completed|..."
        varchar resource_type "conversation|application|document|review|..."
        uuid resource_id
        jsonb event_data "full event payload"
        jsonb before_state "nullable — for mutation events"
        jsonb after_state "nullable — for mutation events"
        varchar ip_address
        varchar user_agent
        boolean is_sensitive "PII involved"
        timestamptz created_at
    }

    users ||--o{ citizen_profiles : "has"
    users ||--o{ human_reviews : "assigned_to"
    citizen_profiles ||--o{ conversations : "participates_in"
    citizen_profiles ||--o{ applications : "files"
    citizen_profiles ||--o{ documents : "owns"
    conversations ||--o{ messages : "contains"
    conversations ||--o{ applications : "spawns"
    benefits ||--o{ benefit_embeddings : "has"
    benefits ||--o{ eligibility_rules : "governs"
    benefits ||--o{ applications : "applied_for"
    eligibility_rules ||--o{ benefit_embeddings : "embedded_in"
    applications ||--o{ documents : "requires"
    applications ||--o{ human_reviews : "may_trigger"
    documents ||--o{ human_reviews : "may_trigger"
    messages ||--o{ human_reviews : "may_trigger"
    users ||--o{ audit_logs : "generates"
    citizen_profiles ||--o{ audit_logs : "subject_of"
```

---

## Schema Notes

### pgvector Configuration
```sql
-- Extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Index for ANN search (benefit_embeddings)
CREATE INDEX benefit_embeddings_vector_idx 
ON benefit_embeddings USING ivfflat (embedding vector_cosine_ops) 
WITH (lists = 100);
```

### JSONB Structures

**`eligibility_rules.rule_logic`**
```json
{
  "conditions": [
    {
      "field": "annual_income",
      "operator": "lte",
      "value": 1.30,
      "unit": "pct_fpl",
      "household_size_adjusted": true
    }
  ],
  "logic": "AND"
}
```

**`citizen_profiles.additional_info`**
```json
{
  "utilities_assistance_needed": true,
  "recent_job_loss": true,
  "months_unemployed": 3,
  "has_medical_expenses": false,
  "child_support_paid": 0,
  "student_status": "not_enrolled"
}
```

**`applications.draft_data`**
```json
{
  "form_fields": {
    "applicant_name": "Jane Doe",
    "dob": "1985-03-15",
    "household_members": [...]
  },
  "field_confidence": {
    "applicant_name": 1.0,
    "dob": 1.0,
    "household_members": 0.7
  },
  "autofill_source": "citizen_profile_v2"
}
```
