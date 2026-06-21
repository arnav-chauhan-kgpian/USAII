-- =============================================================================
-- Sentinel — PostgreSQL Schema
-- PostgreSQL 16 + pgvector
-- =============================================================================

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- for text search

-- =============================================================================
-- ENUM TYPES
-- =============================================================================

CREATE TYPE user_role AS ENUM ('citizen', 'case_worker', 'admin', 'super_admin');
CREATE TYPE gender_type AS ENUM ('male', 'female', 'non_binary', 'prefer_not_to_say', 'other');
CREATE TYPE marital_status_type AS ENUM ('single', 'married', 'divorced', 'widowed', 'separated', 'domestic_partnership');
CREATE TYPE income_type AS ENUM ('employed', 'self_employed', 'unemployed', 'disability', 'retired', 'student', 'none');
CREATE TYPE citizenship_status_type AS ENUM ('us_citizen', 'permanent_resident', 'refugee', 'asylee', 'daca', 'other');
CREATE TYPE housing_status_type AS ENUM ('owned', 'rented', 'homeless', 'shelter', 'temporary', 'other');
CREATE TYPE benefit_level AS ENUM ('federal', 'state', 'local');
CREATE TYPE conversation_status AS ENUM ('active', 'completed', 'escalated', 'archived');
CREATE TYPE conversation_phase AS ENUM ('intake', 'eligibility', 'documents', 'filing', 'review', 'completed');
CREATE TYPE message_role AS ENUM ('user', 'assistant', 'system', 'tool');
CREATE TYPE message_intent AS ENUM ('intake', 'eligibility_check', 'doc_request', 'filing', 'escalation', 'general', 'clarification');
CREATE TYPE application_status AS ENUM ('draft', 'incomplete', 'ready_to_submit', 'submitted', 'under_review', 'approved', 'rejected', 'withdrawn', 'appealed');
CREATE TYPE document_type AS ENUM (
    'government_id', 'passport', 'drivers_license', 'birth_certificate',
    'social_security_card', 'proof_of_income', 'pay_stub', 'tax_return',
    'bank_statement', 'utility_bill', 'lease_agreement', 'mortgage_statement',
    'proof_of_disability', 'medical_records', 'proof_of_pregnancy',
    'immigration_documents', 'veteran_discharge_papers', 'other'
);
CREATE TYPE document_status AS ENUM ('uploaded', 'processing', 'verified', 'rejected', 'needs_review', 'expired');
CREATE TYPE review_type AS ENUM ('eligibility', 'document_verification', 'application', 'appeal', 'fraud_check');
CREATE TYPE review_priority AS ENUM ('low', 'medium', 'high', 'urgent');
CREATE TYPE review_status AS ENUM ('pending', 'in_progress', 'completed', 'cancelled', 'reassigned');
CREATE TYPE review_decision AS ENUM ('approved', 'rejected', 'modified', 'returned_to_citizen', 'escalated_further');
CREATE TYPE audit_actor_type AS ENUM ('citizen', 'case_worker', 'admin', 'ai_agent', 'system');
CREATE TYPE chunk_type AS ENUM ('rule', 'description', 'faq', 'example', 'eligibility_criteria');

-- =============================================================================
-- TABLE: users
-- =============================================================================

CREATE TABLE users (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email               VARCHAR(255) NOT NULL UNIQUE,
    password_hash       VARCHAR(255) NOT NULL,
    role                user_role NOT NULL DEFAULT 'citizen',
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    verification_token  VARCHAR(255),
    reset_token         VARCHAR(255),
    reset_token_expiry  TIMESTAMPTZ,
    mfa_secret          VARCHAR(255),          -- TOTP secret, nullable
    mfa_enabled         BOOLEAN NOT NULL DEFAULT FALSE,
    failed_login_count  SMALLINT NOT NULL DEFAULT 0,
    locked_until        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_login_at       TIMESTAMPTZ,
    deleted_at          TIMESTAMPTZ           -- soft delete
);

CREATE INDEX idx_users_email ON users (email);
CREATE INDEX idx_users_role ON users (role);
CREATE INDEX idx_users_active ON users (is_active) WHERE deleted_at IS NULL;

-- =============================================================================
-- TABLE: citizen_profiles
-- =============================================================================

CREATE TABLE citizen_profiles (
    id                          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                     UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,

    -- Personal information
    first_name                  VARCHAR(100),
    last_name                   VARCHAR(100),
    date_of_birth               DATE,
    ssn_last4                   CHAR(4),                    -- never store full SSN
    gender                      gender_type,
    marital_status              marital_status_type,
    phone_number                VARCHAR(20),
    preferred_language          VARCHAR(10) DEFAULT 'en',

    -- Household
    household_size              SMALLINT CHECK (household_size >= 1 AND household_size <= 20),
    number_of_children          SMALLINT DEFAULT 0,
    has_children                BOOLEAN GENERATED ALWAYS AS (number_of_children > 0) STORED,
    is_pregnant                 BOOLEAN DEFAULT FALSE,

    -- Financial
    annual_income               DECIMAL(12, 2) CHECK (annual_income >= 0),
    income_type                 income_type,
    has_assets                  BOOLEAN DEFAULT FALSE,
    asset_value                 DECIMAL(12, 2),
    monthly_expenses            DECIMAL(10, 2),

    -- Status flags
    is_veteran                  BOOLEAN DEFAULT FALSE,
    is_disabled                 BOOLEAN DEFAULT FALSE,
    disability_type             VARCHAR(100),
    citizenship_status          citizenship_status_type,
    is_student                  BOOLEAN DEFAULT FALSE,

    -- Housing
    housing_status              housing_status_type,
    state_of_residence          CHAR(2),                    -- ISO state code
    zip_code                    VARCHAR(10),
    county                      VARCHAR(100),

    -- Profile completeness
    profile_completeness_pct    SMALLINT NOT NULL DEFAULT 0 CHECK (profile_completeness_pct BETWEEN 0 AND 100),
    intake_completed            BOOLEAN NOT NULL DEFAULT FALSE,

    -- Flexible extra fields captured during AI conversation
    additional_info             JSONB NOT NULL DEFAULT '{}',

    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_citizen_profiles_user_id ON citizen_profiles (user_id);
CREATE INDEX idx_citizen_profiles_state ON citizen_profiles (state_of_residence);
CREATE INDEX idx_citizen_profiles_completeness ON citizen_profiles (profile_completeness_pct);
CREATE INDEX idx_citizen_profiles_additional ON citizen_profiles USING gin (additional_info);

-- =============================================================================
-- TABLE: conversations
-- =============================================================================

CREATE TABLE conversations (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    citizen_id          UUID NOT NULL REFERENCES citizen_profiles(id) ON DELETE CASCADE,
    status              conversation_status NOT NULL DEFAULT 'active',
    current_phase       conversation_phase NOT NULL DEFAULT 'intake',

    -- LangGraph checkpoint state (full serialized graph state)
    graph_state         JSONB NOT NULL DEFAULT '{}',

    -- Metadata
    message_count       INTEGER NOT NULL DEFAULT 0,
    title               VARCHAR(255),                       -- AI-generated conversation title
    summary             TEXT,                               -- AI-generated summary

    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at        TIMESTAMPTZ
);

CREATE INDEX idx_conversations_citizen_id ON conversations (citizen_id);
CREATE INDEX idx_conversations_status ON conversations (status);
CREATE INDEX idx_conversations_phase ON conversations (current_phase);
CREATE INDEX idx_conversations_created ON conversations (created_at DESC);

-- =============================================================================
-- TABLE: messages
-- =============================================================================

CREATE TABLE messages (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    conversation_id     UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role                message_role NOT NULL,
    content             TEXT NOT NULL,

    -- AI metadata
    intent              message_intent,
    confidence_score    FLOAT CHECK (confidence_score BETWEEN 0.0 AND 1.0),
    model_used          VARCHAR(50),                        -- e.g. 'gpt-4.1'
    prompt_tokens       INTEGER,
    completion_tokens   INTEGER,
    latency_ms          INTEGER,

    -- Tool call tracking
    tool_calls          JSONB,                              -- LangChain tool calls made
    tool_results        JSONB,                              -- Results from tool calls

    -- Flags
    requires_review     BOOLEAN NOT NULL DEFAULT FALSE,
    is_sensitive        BOOLEAN NOT NULL DEFAULT FALSE,     -- contains PII

    -- Position in conversation
    sequence_number     INTEGER NOT NULL,

    metadata            JSONB NOT NULL DEFAULT '{}',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_messages_conversation_id ON messages (conversation_id);
CREATE INDEX idx_messages_role ON messages (role);
CREATE INDEX idx_messages_intent ON messages (intent);
CREATE INDEX idx_messages_requires_review ON messages (requires_review) WHERE requires_review = TRUE;
CREATE INDEX idx_messages_created ON messages (created_at DESC);
-- Ensure ordered retrieval
CREATE UNIQUE INDEX idx_messages_conversation_sequence ON messages (conversation_id, sequence_number);

-- =============================================================================
-- TABLE: benefits
-- =============================================================================

CREATE TABLE benefits (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    program_code            VARCHAR(50) NOT NULL UNIQUE,    -- 'SNAP', 'MEDICAID', 'SSI', etc.
    program_name            VARCHAR(255) NOT NULL,
    agency                  VARCHAR(100) NOT NULL,          -- 'USDA', 'HHS', 'SSA'
    level                   benefit_level NOT NULL DEFAULT 'federal',
    state_code              CHAR(2),                        -- NULL for federal programs

    description             TEXT NOT NULL,
    eligibility_summary     TEXT NOT NULL,
    program_details_url     VARCHAR(500),
    application_url         VARCHAR(500),

    -- Document requirements
    required_documents      JSONB NOT NULL DEFAULT '[]',    -- array of document_type
    optional_documents      JSONB NOT NULL DEFAULT '[]',

    -- Program parameters (for rule engine)
    max_income_pct_fpl      DECIMAL(5, 2),                 -- e.g. 130 for 130% FPL
    min_age                 SMALLINT,
    max_age                 SMALLINT,
    requires_citizenship    BOOLEAN DEFAULT TRUE,

    is_active               BOOLEAN NOT NULL DEFAULT TRUE,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_benefits_program_code ON benefits (program_code);
CREATE INDEX idx_benefits_level ON benefits (level);
CREATE INDEX idx_benefits_state ON benefits (state_code);
CREATE INDEX idx_benefits_active ON benefits (is_active) WHERE is_active = TRUE;

-- =============================================================================
-- TABLE: eligibility_rules
-- =============================================================================

CREATE TABLE eligibility_rules (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    benefit_id          UUID NOT NULL REFERENCES benefits(id) ON DELETE CASCADE,
    rule_code           VARCHAR(100) NOT NULL UNIQUE,
    rule_type           VARCHAR(50) NOT NULL,               -- 'income', 'age', 'citizenship', etc.
    rule_description    TEXT NOT NULL,                      -- human-readable

    -- Structured rule definition (parsed by rule engine)
    rule_logic          JSONB NOT NULL,

    -- Operator-value pair (for simple rules)
    operator            VARCHAR(20),                        -- 'lte', 'gte', 'eq', 'in', 'between'
    threshold_value     DECIMAL(12, 4),
    threshold_unit      VARCHAR(50),                        -- 'pct_fpl', 'usd', 'years', 'persons'

    -- Weighting
    weight              FLOAT NOT NULL DEFAULT 1.0,
    is_hard_requirement BOOLEAN NOT NULL DEFAULT TRUE,      -- FALSE = weighted/soft

    -- Source
    regulatory_citation VARCHAR(255),                       -- e.g. '7 CFR 273.9'
    effective_date      DATE,
    expiry_date         DATE,

    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_eligibility_rules_benefit_id ON eligibility_rules (benefit_id);
CREATE INDEX idx_eligibility_rules_type ON eligibility_rules (rule_type);
CREATE INDEX idx_eligibility_rules_active ON eligibility_rules (is_active) WHERE is_active = TRUE;

-- =============================================================================
-- TABLE: benefit_embeddings
-- =============================================================================

CREATE TABLE benefit_embeddings (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    benefit_id          UUID NOT NULL REFERENCES benefits(id) ON DELETE CASCADE,
    rule_id             UUID REFERENCES eligibility_rules(id) ON DELETE SET NULL,

    chunk_text          TEXT NOT NULL,
    embedding           VECTOR(1536) NOT NULL,              -- text-embedding-3-large
    chunk_type          chunk_type NOT NULL DEFAULT 'rule',
    chunk_index         INTEGER NOT NULL,

    metadata            JSONB NOT NULL DEFAULT '{}',        -- source, section, page refs

    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- IVFFlat index for fast ANN search
CREATE INDEX benefit_embeddings_vector_idx
ON benefit_embeddings
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

CREATE INDEX idx_benefit_embeddings_benefit_id ON benefit_embeddings (benefit_id);
CREATE INDEX idx_benefit_embeddings_rule_id ON benefit_embeddings (rule_id);
CREATE INDEX idx_benefit_embeddings_type ON benefit_embeddings (chunk_type);

-- =============================================================================
-- TABLE: applications
-- =============================================================================

CREATE TABLE applications (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    citizen_id              UUID NOT NULL REFERENCES citizen_profiles(id) ON DELETE RESTRICT,
    benefit_id              UUID NOT NULL REFERENCES benefits(id) ON DELETE RESTRICT,
    conversation_id         UUID REFERENCES conversations(id) ON DELETE SET NULL,

    status                  application_status NOT NULL DEFAULT 'draft',

    -- AI-generated draft
    draft_data              JSONB NOT NULL DEFAULT '{}',    -- prefilled fields
    missing_fields          JSONB NOT NULL DEFAULT '[]',    -- blocking gaps

    -- Snapshot at submission
    submitted_data          JSONB,

    -- AI analysis
    ai_confidence_score     FLOAT CHECK (ai_confidence_score BETWEEN 0.0 AND 1.0),
    ai_reasoning            TEXT,
    ai_model_version        VARCHAR(50),

    -- External tracking
    external_reference_id   VARCHAR(255),                   -- agency-assigned ID

    -- Lifecycle timestamps
    submitted_at            TIMESTAMPTZ,
    under_review_at         TIMESTAMPTZ,
    decided_at              TIMESTAMPTZ,

    -- Decision
    decision                VARCHAR(20) CHECK (decision IN ('approved', 'rejected', 'pending')),
    decision_reason         TEXT,
    approved_amount         DECIMAL(10, 2),                 -- benefit amount if approved
    approval_period_months  SMALLINT,

    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Prevent duplicate active applications for same benefit
    UNIQUE NULLS NOT DISTINCT (citizen_id, benefit_id, status)
);

CREATE INDEX idx_applications_citizen_id ON applications (citizen_id);
CREATE INDEX idx_applications_benefit_id ON applications (benefit_id);
CREATE INDEX idx_applications_status ON applications (status);
CREATE INDEX idx_applications_submitted_at ON applications (submitted_at DESC);
CREATE INDEX idx_applications_conversation ON applications (conversation_id);

-- =============================================================================
-- TABLE: documents
-- =============================================================================

CREATE TABLE documents (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    citizen_id              UUID NOT NULL REFERENCES citizen_profiles(id) ON DELETE CASCADE,
    application_id          UUID REFERENCES applications(id) ON DELETE SET NULL,

    document_type           document_type NOT NULL,
    original_filename       VARCHAR(255) NOT NULL,
    storage_path            VARCHAR(500) NOT NULL,          -- Supabase path
    storage_url             VARCHAR(500) NOT NULL,          -- signed URL cache
    file_size_bytes         BIGINT NOT NULL,
    mime_type               VARCHAR(100) NOT NULL,
    checksum_sha256         CHAR(64) NOT NULL,              -- integrity check

    status                  document_status NOT NULL DEFAULT 'uploaded',

    -- AI extraction results
    extracted_fields        JSONB NOT NULL DEFAULT '{}',    -- structured OCR output
    validation_flags        JSONB NOT NULL DEFAULT '[]',    -- mismatch reasons
    extraction_confidence   FLOAT CHECK (extraction_confidence BETWEEN 0.0 AND 1.0),

    -- Document validity
    issue_date              DATE,
    expiry_date             DATE,
    is_expired              BOOLEAN GENERATED ALWAYS AS (
                                expiry_date IS NOT NULL AND expiry_date < CURRENT_DATE
                            ) STORED,

    -- Version tracking (re-uploads)
    version                 SMALLINT NOT NULL DEFAULT 1,
    previous_version_id     UUID REFERENCES documents(id),

    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_documents_citizen_id ON documents (citizen_id);
CREATE INDEX idx_documents_application_id ON documents (application_id);
CREATE INDEX idx_documents_type ON documents (document_type);
CREATE INDEX idx_documents_status ON documents (status);
CREATE INDEX idx_documents_expiry ON documents (expiry_date) WHERE expiry_date IS NOT NULL;

-- =============================================================================
-- TABLE: human_reviews
-- =============================================================================

CREATE TABLE human_reviews (
    id                          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- What triggered this review
    application_id              UUID REFERENCES applications(id) ON DELETE CASCADE,
    document_id                 UUID REFERENCES documents(id) ON DELETE SET NULL,
    message_id                  UUID REFERENCES messages(id) ON DELETE SET NULL,
    conversation_id             UUID REFERENCES conversations(id) ON DELETE SET NULL,
    citizen_id                  UUID NOT NULL REFERENCES citizen_profiles(id) ON DELETE CASCADE,

    -- Assignment
    assigned_to                 UUID REFERENCES users(id) ON DELETE SET NULL,

    -- Review classification
    review_type                 review_type NOT NULL,
    priority                    review_priority NOT NULL DEFAULT 'medium',
    status                      review_status NOT NULL DEFAULT 'pending',

    -- Escalation context
    escalation_reason           TEXT NOT NULL,
    ai_confidence_at_escalation FLOAT,
    ai_context                  JSONB NOT NULL DEFAULT '{}', -- full AI state snapshot

    -- Case worker decision
    decision                    review_decision,
    reviewer_notes              TEXT,
    modified_data               JSONB,                      -- if decision = modified

    -- SLA tracking
    sla_hours                   SMALLINT NOT NULL DEFAULT 24,
    sla_deadline                TIMESTAMPTZ GENERATED ALWAYS AS (
                                    created_at + (sla_hours || ' hours')::INTERVAL
                                ) STORED,
    sla_breached                BOOLEAN GENERATED ALWAYS AS FALSE STORED, -- updated by trigger

    -- Timestamps
    assigned_at                 TIMESTAMPTZ,
    started_at                  TIMESTAMPTZ,
    completed_at                TIMESTAMPTZ,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_human_reviews_application_id ON human_reviews (application_id);
CREATE INDEX idx_human_reviews_citizen_id ON human_reviews (citizen_id);
CREATE INDEX idx_human_reviews_assigned_to ON human_reviews (assigned_to);
CREATE INDEX idx_human_reviews_status ON human_reviews (status);
CREATE INDEX idx_human_reviews_priority ON human_reviews (priority);
CREATE INDEX idx_human_reviews_sla_deadline ON human_reviews (sla_deadline);
CREATE INDEX idx_human_reviews_created ON human_reviews (created_at DESC);

-- =============================================================================
-- TABLE: audit_logs
-- (Immutable — no updates or deletes allowed)
-- =============================================================================

CREATE TABLE audit_logs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- Actor
    user_id             UUID REFERENCES users(id) ON DELETE SET NULL,
    citizen_id          UUID REFERENCES citizen_profiles(id) ON DELETE SET NULL,
    actor_type          audit_actor_type NOT NULL,
    actor_identifier    VARCHAR(255),                       -- user_id or 'ai_agent:intake_agent'

    -- Related resources
    conversation_id     UUID REFERENCES conversations(id) ON DELETE SET NULL,
    application_id      UUID REFERENCES applications(id) ON DELETE SET NULL,
    review_id           UUID REFERENCES human_reviews(id) ON DELETE SET NULL,

    -- Event
    event_type          VARCHAR(100) NOT NULL,              -- 'message.sent', 'eligibility.checked', etc.
    resource_type       VARCHAR(50) NOT NULL,               -- 'conversation', 'application', etc.
    resource_id         UUID NOT NULL,

    -- Payload
    event_data          JSONB NOT NULL DEFAULT '{}',
    before_state        JSONB,                              -- for mutation events
    after_state         JSONB,                              -- for mutation events

    -- Request context
    ip_address          INET,
    user_agent          VARCHAR(500),
    request_id          UUID,                               -- correlation ID

    -- Sensitivity
    is_sensitive        BOOLEAN NOT NULL DEFAULT FALSE,

    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
    -- NOTE: No updated_at — audit logs are append-only
);

CREATE INDEX idx_audit_logs_user_id ON audit_logs (user_id);
CREATE INDEX idx_audit_logs_citizen_id ON audit_logs (citizen_id);
CREATE INDEX idx_audit_logs_application_id ON audit_logs (application_id);
CREATE INDEX idx_audit_logs_event_type ON audit_logs (event_type);
CREATE INDEX idx_audit_logs_resource ON audit_logs (resource_type, resource_id);
CREATE INDEX idx_audit_logs_created ON audit_logs (created_at DESC);
CREATE INDEX idx_audit_logs_request_id ON audit_logs (request_id);

-- Prevent any modification to audit_logs
CREATE RULE no_update_audit_logs AS ON UPDATE TO audit_logs DO INSTEAD NOTHING;
CREATE RULE no_delete_audit_logs AS ON DELETE TO audit_logs DO INSTEAD NOTHING;

-- =============================================================================
-- TRIGGERS
-- =============================================================================

-- Auto-update updated_at
CREATE OR REPLACE FUNCTION trigger_set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_updated_at_users
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION trigger_set_updated_at();

CREATE TRIGGER set_updated_at_citizen_profiles
    BEFORE UPDATE ON citizen_profiles
    FOR EACH ROW EXECUTE FUNCTION trigger_set_updated_at();

CREATE TRIGGER set_updated_at_conversations
    BEFORE UPDATE ON conversations
    FOR EACH ROW EXECUTE FUNCTION trigger_set_updated_at();

CREATE TRIGGER set_updated_at_benefits
    BEFORE UPDATE ON benefits
    FOR EACH ROW EXECUTE FUNCTION trigger_set_updated_at();

CREATE TRIGGER set_updated_at_applications
    BEFORE UPDATE ON applications
    FOR EACH ROW EXECUTE FUNCTION trigger_set_updated_at();

CREATE TRIGGER set_updated_at_documents
    BEFORE UPDATE ON documents
    FOR EACH ROW EXECUTE FUNCTION trigger_set_updated_at();

CREATE TRIGGER set_updated_at_human_reviews
    BEFORE UPDATE ON human_reviews
    FOR EACH ROW EXECUTE FUNCTION trigger_set_updated_at();

-- Auto-increment message sequence
CREATE OR REPLACE FUNCTION set_message_sequence()
RETURNS TRIGGER AS $$
BEGIN
    SELECT COALESCE(MAX(sequence_number), 0) + 1
    INTO NEW.sequence_number
    FROM messages
    WHERE conversation_id = NEW.conversation_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_message_sequence_trigger
    BEFORE INSERT ON messages
    FOR EACH ROW EXECUTE FUNCTION set_message_sequence();

-- Increment conversation message count
CREATE OR REPLACE FUNCTION increment_conversation_message_count()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE conversations SET message_count = message_count + 1
    WHERE id = NEW.conversation_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER increment_message_count
    AFTER INSERT ON messages
    FOR EACH ROW EXECUTE FUNCTION increment_conversation_message_count();

-- =============================================================================
-- VIEWS
-- =============================================================================

-- Active pending reviews with SLA urgency
CREATE VIEW v_pending_reviews AS
SELECT
    hr.*,
    cp.first_name || ' ' || cp.last_name AS citizen_name,
    b.program_name,
    EXTRACT(EPOCH FROM (hr.sla_deadline - NOW())) / 3600 AS hours_remaining,
    CASE
        WHEN NOW() > hr.sla_deadline THEN 'breached'
        WHEN NOW() > hr.sla_deadline - INTERVAL '4 hours' THEN 'critical'
        WHEN NOW() > hr.sla_deadline - INTERVAL '12 hours' THEN 'warning'
        ELSE 'ok'
    END AS sla_status
FROM human_reviews hr
JOIN citizen_profiles cp ON hr.citizen_id = cp.id
LEFT JOIN applications a ON hr.application_id = a.id
LEFT JOIN benefits b ON a.benefit_id = b.id
WHERE hr.status IN ('pending', 'in_progress')
ORDER BY hr.priority DESC, hr.sla_deadline ASC;

-- Citizen benefit eligibility summary
CREATE VIEW v_citizen_eligibility_summary AS
SELECT
    cp.id AS citizen_id,
    cp.first_name || ' ' || cp.last_name AS citizen_name,
    b.program_code,
    b.program_name,
    a.status AS application_status,
    a.ai_confidence_score,
    a.decision,
    a.created_at AS application_date
FROM citizen_profiles cp
CROSS JOIN benefits b
LEFT JOIN applications a ON a.citizen_id = cp.id AND a.benefit_id = b.id
WHERE b.is_active = TRUE;
