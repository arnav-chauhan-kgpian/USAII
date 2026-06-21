-- =============================================================================
-- Benefits Knowledge Graph — PostgreSQL Schema
-- Designed for hybrid retrieval: structured filtering + pgvector + full-text BM25
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- =============================================================================
-- ENUM TYPES (knowledge-graph specific)
-- =============================================================================

CREATE TYPE kg_benefit_type AS ENUM (
    'food', 'healthcare', 'cash_assistance', 'housing', 'energy',
    'child_care', 'education', 'unemployment', 'disability', 'veteran',
    'tax_credit', 'nutrition', 'employment_support'
);

CREATE TYPE kg_renewal_frequency AS ENUM (
    'monthly', 'quarterly', 'biannual', 'annual', 'biennial', 'once', 'continuous'
);

CREATE TYPE kg_rule_type AS ENUM (
    'income', 'age', 'citizenship', 'residency', 'household', 'disability',
    'categorical', 'employment', 'student', 'veteran', 'asset', 'procedural'
);

CREATE TYPE kg_verification_type AS ENUM (
    'document_upload', 'self_attestation', 'government_verify', 'third_party', 'interview'
);

CREATE TYPE kg_edge_type AS ENUM (
    'ELIGIBLE_FOR', 'HAS_RULE', 'REQUIRES', 'HAS_APPLICATION',
    'RELATED_TO', 'SUBSTITUTES', 'REQUIRES_RULE'
);

-- =============================================================================
-- kg_benefits  — Benefit nodes
-- =============================================================================

CREATE TABLE kg_benefits (
    id                  TEXT PRIMARY KEY,
    program_code        VARCHAR(50) NOT NULL UNIQUE,
    name                VARCHAR(255) NOT NULL,
    short_name          VARCHAR(100),
    description         TEXT NOT NULL,
    eligibility_summary TEXT NOT NULL,

    -- Organization
    agency              VARCHAR(100) NOT NULL,
    federal_or_state    VARCHAR(20) NOT NULL,        -- 'federal' | 'state' | 'local'
    state               CHAR(2),
    program_type        kg_benefit_type NOT NULL,

    -- Benefit value (denormalized for filtering)
    benefit_amount      JSONB NOT NULL,              -- BenefitAmount serialized
    benefit_value_min   DECIMAL(10, 2),              -- for range filtering
    benefit_value_max   DECIMAL(10, 2),
    renewal_frequency   kg_renewal_frequency NOT NULL DEFAULT 'annual',

    -- Discovery
    official_url        VARCHAR(500),
    info_url            VARCHAR(500),
    tags                TEXT[] NOT NULL DEFAULT '{}',
    alternative_names   TEXT[] NOT NULL DEFAULT '{}',

    -- Full-text search vector (BM25 via ts_rank)
    fts                 TSVECTOR GENERATED ALWAYS AS (
                            setweight(to_tsvector('english', coalesce(name, '')), 'A') ||
                            setweight(to_tsvector('english', coalesce(short_name, '')), 'A') ||
                            setweight(to_tsvector('english', array_to_string(alternative_names, ' ')), 'A') ||
                            setweight(to_tsvector('english', coalesce(description, '')), 'B') ||
                            setweight(to_tsvector('english', coalesce(eligibility_summary, '')), 'C') ||
                            setweight(to_tsvector('english', array_to_string(tags, ' ')), 'D')
                        ) STORED,

    -- Meta
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    last_verified_at    DATE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX kg_benefits_program_code_idx      ON kg_benefits (program_code);
CREATE INDEX kg_benefits_state_idx             ON kg_benefits (state);
CREATE INDEX kg_benefits_level_idx             ON kg_benefits (federal_or_state);
CREATE INDEX kg_benefits_program_type_idx      ON kg_benefits (program_type);
CREATE INDEX kg_benefits_tags_gin              ON kg_benefits USING GIN (tags);
CREATE INDEX kg_benefits_alt_names_gin         ON kg_benefits USING GIN (alternative_names);
CREATE INDEX kg_benefits_fts_idx               ON kg_benefits USING GIN (fts);
CREATE INDEX kg_benefits_name_trgm_idx         ON kg_benefits USING GIN (name gin_trgm_ops);
CREATE INDEX kg_benefits_active_idx            ON kg_benefits (is_active) WHERE is_active = TRUE;
CREATE INDEX kg_benefits_benefit_amount_gin    ON kg_benefits USING GIN (benefit_amount);

-- =============================================================================
-- kg_eligibility_rules
-- =============================================================================

CREATE TABLE kg_eligibility_rules (
    id                      TEXT PRIMARY KEY,
    benefit_id              TEXT NOT NULL REFERENCES kg_benefits(id) ON DELETE CASCADE,
    rule_code               VARCHAR(100) NOT NULL UNIQUE,
    rule_type               kg_rule_type NOT NULL,
    description             TEXT NOT NULL,

    -- Field-spec form (typed columns for fast filtering)
    income_limit            JSONB,           -- IncomeThreshold
    age_min                 SMALLINT,
    age_max                 SMALLINT,
    student_requirement     JSONB,
    employment_requirement  JSONB,
    citizenship_requirement TEXT[],
    household_size_min      SMALLINT,
    household_size_max      SMALLINT,
    disability_requirement  BOOLEAN,
    veteran_requirement     BOOLEAN,
    special_conditions      TEXT[] NOT NULL DEFAULT '{}',

    -- Generic operator form
    operator                VARCHAR(20),
    threshold_value         DECIMAL(12, 4),
    threshold_unit          VARCHAR(50),
    rule_logic              JSONB NOT NULL DEFAULT '{}',

    -- Meta
    is_hard_requirement     BOOLEAN NOT NULL DEFAULT TRUE,
    weight                  FLOAT NOT NULL DEFAULT 1.0,
    regulatory_citation     VARCHAR(255),
    effective_date          DATE,
    expiry_date             DATE,
    is_active               BOOLEAN NOT NULL DEFAULT TRUE,

    searchable_text         TEXT,
    fts                     TSVECTOR GENERATED ALWAYS AS (
                                to_tsvector('english', coalesce(description, '') || ' ' || coalesce(searchable_text, ''))
                            ) STORED,

    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX kg_rules_benefit_id_idx    ON kg_eligibility_rules (benefit_id);
CREATE INDEX kg_rules_rule_type_idx     ON kg_eligibility_rules (rule_type);
CREATE INDEX kg_rules_active_idx        ON kg_eligibility_rules (is_active) WHERE is_active = TRUE;
CREATE INDEX kg_rules_fts_idx           ON kg_eligibility_rules USING GIN (fts);
CREATE INDEX kg_rules_income_limit_gin  ON kg_eligibility_rules USING GIN (income_limit);
CREATE INDEX kg_rules_citizenship_gin   ON kg_eligibility_rules USING GIN (citizenship_requirement);

-- =============================================================================
-- kg_documents
-- =============================================================================

CREATE TABLE kg_documents (
    id                  TEXT PRIMARY KEY,
    benefit_id          TEXT NOT NULL REFERENCES kg_benefits(id) ON DELETE CASCADE,
    name                VARCHAR(255) NOT NULL,
    document_type       VARCHAR(100) NOT NULL,
    description         TEXT,
    required            BOOLEAN NOT NULL DEFAULT TRUE,
    alternatives        TEXT[] NOT NULL DEFAULT '{}',
    verification_type   kg_verification_type NOT NULL DEFAULT 'document_upload',
    expiry_window_days  SMALLINT,
    example_documents   TEXT[] NOT NULL DEFAULT '{}',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX kg_documents_benefit_id_idx   ON kg_documents (benefit_id);
CREATE INDEX kg_documents_type_idx         ON kg_documents (document_type);
CREATE INDEX kg_documents_alternatives_gin ON kg_documents USING GIN (alternatives);

-- =============================================================================
-- kg_applications
-- =============================================================================

CREATE TABLE kg_applications (
    id                              TEXT PRIMARY KEY,
    benefit_id                      TEXT NOT NULL UNIQUE REFERENCES kg_benefits(id) ON DELETE CASCADE,
    steps                           JSONB NOT NULL DEFAULT '[]',
    deadlines                       TEXT[] NOT NULL DEFAULT '{}',
    estimated_total_minutes         INTEGER,
    online_available                BOOLEAN NOT NULL DEFAULT FALSE,
    online_url                      VARCHAR(500),
    phone_available                 BOOLEAN NOT NULL DEFAULT FALSE,
    phone_number                    VARCHAR(30),
    in_person_available             BOOLEAN NOT NULL DEFAULT FALSE,
    office_locator_url              VARCHAR(500),
    office_locations                JSONB NOT NULL DEFAULT '[]',
    typical_processing_days         INTEGER,
    expedited_processing_available  BOOLEAN NOT NULL DEFAULT FALSE,
    expedited_criteria              TEXT[] NOT NULL DEFAULT '{}',
    created_at                      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================================================
-- kg_edges  — Generic typed edges (the graph adjacency)
-- =============================================================================

CREATE TABLE kg_edges (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    from_id     TEXT NOT NULL,
    to_id       TEXT NOT NULL,
    edge_type   kg_edge_type NOT NULL,
    weight      FLOAT NOT NULL DEFAULT 1.0 CHECK (weight BETWEEN 0.0 AND 1.0),
    properties  JSONB NOT NULL DEFAULT '{}',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (from_id, to_id, edge_type)
);

CREATE INDEX kg_edges_from_id_idx     ON kg_edges (from_id);
CREATE INDEX kg_edges_to_id_idx       ON kg_edges (to_id);
CREATE INDEX kg_edges_edge_type_idx   ON kg_edges (edge_type);
CREATE INDEX kg_edges_composite_idx   ON kg_edges (from_id, edge_type, weight DESC);

-- =============================================================================
-- kg_embeddings  — Vector index for hybrid retrieval
-- =============================================================================

CREATE TABLE kg_embeddings (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_type     VARCHAR(30) NOT NULL,    -- benefit | rule | document | application | faq
    source_id       TEXT NOT NULL,
    benefit_id      TEXT NOT NULL REFERENCES kg_benefits(id) ON DELETE CASCADE,

    -- Chunk
    chunk_type      VARCHAR(40) NOT NULL,    -- overview | eligibility | application_process | documents | faq | rule
    chunk_index     INTEGER NOT NULL DEFAULT 0,
    chunk_text      TEXT NOT NULL,
    chunk_tokens    INTEGER,

    -- The actual vector
    embedding       VECTOR(1536) NOT NULL,

    -- BM25 also lives here so a single index can serve both
    fts             TSVECTOR GENERATED ALWAYS AS (to_tsvector('english', chunk_text)) STORED,

    -- Denormalized metadata for fast pre-filter
    state           CHAR(2),
    program_type    kg_benefit_type,
    federal_or_state VARCHAR(20),
    tags            TEXT[] NOT NULL DEFAULT '{}',

    metadata        JSONB NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (source_type, source_id, chunk_index)
);

-- IVFFlat for fast ANN
CREATE INDEX kg_embeddings_vec_idx ON kg_embeddings
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- HNSW alternative (better recall, more memory; comment out the IVFFlat if used)
-- CREATE INDEX kg_embeddings_hnsw_idx ON kg_embeddings
--     USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

CREATE INDEX kg_embeddings_benefit_id_idx ON kg_embeddings (benefit_id);
CREATE INDEX kg_embeddings_chunk_type_idx ON kg_embeddings (chunk_type);
CREATE INDEX kg_embeddings_state_idx      ON kg_embeddings (state);
CREATE INDEX kg_embeddings_prog_type_idx  ON kg_embeddings (program_type);
CREATE INDEX kg_embeddings_fts_idx        ON kg_embeddings USING GIN (fts);
CREATE INDEX kg_embeddings_tags_gin       ON kg_embeddings USING GIN (tags);
CREATE INDEX kg_embeddings_metadata_gin   ON kg_embeddings USING GIN (metadata);

-- =============================================================================
-- VIEWS
-- =============================================================================

-- Benefit + all its rules + all its documents in one row (for the agent context)
CREATE VIEW kg_benefit_with_context AS
SELECT
    b.*,
    COALESCE(jsonb_agg(DISTINCT to_jsonb(r)) FILTER (WHERE r.id IS NOT NULL), '[]') AS rules,
    COALESCE(jsonb_agg(DISTINCT to_jsonb(d)) FILTER (WHERE d.id IS NOT NULL), '[]') AS documents,
    to_jsonb(ap)                                                                   AS application
FROM kg_benefits b
LEFT JOIN kg_eligibility_rules r ON r.benefit_id = b.id AND r.is_active = TRUE
LEFT JOIN kg_documents d         ON d.benefit_id = b.id
LEFT JOIN kg_applications ap     ON ap.benefit_id = b.id
WHERE b.is_active = TRUE
GROUP BY b.id, ap.id;

-- =============================================================================
-- HYBRID SEARCH FUNCTION
-- =============================================================================

CREATE OR REPLACE FUNCTION kg_hybrid_search(
    query_text       TEXT,
    query_embedding  VECTOR(1536),
    p_state          CHAR(2)   DEFAULT NULL,
    p_program_types  TEXT[]    DEFAULT NULL,
    p_levels         TEXT[]    DEFAULT NULL,
    p_tags           TEXT[]    DEFAULT NULL,
    p_top_k          INT       DEFAULT 30,
    p_vector_weight  FLOAT     DEFAULT 0.6,
    p_bm25_weight    FLOAT     DEFAULT 0.4
)
RETURNS TABLE (
    embedding_id    UUID,
    benefit_id      TEXT,
    source_type     TEXT,
    source_id       TEXT,
    chunk_type      TEXT,
    chunk_text      TEXT,
    vector_score    FLOAT,
    bm25_score      FLOAT,
    hybrid_score    FLOAT,
    metadata        JSONB
) AS $$
BEGIN
    RETURN QUERY
    WITH filtered AS (
        SELECT e.*
        FROM kg_embeddings e
        WHERE (p_state IS NULL OR e.state IS NULL OR e.state = p_state OR e.federal_or_state = 'federal')
          AND (p_program_types IS NULL OR e.program_type::text = ANY(p_program_types))
          AND (p_levels IS NULL OR e.federal_or_state = ANY(p_levels))
          AND (p_tags IS NULL OR e.tags && p_tags)
    ),
    vector_search AS (
        SELECT f.id, 1.0 - (f.embedding <=> query_embedding) AS v_score
        FROM filtered f
        ORDER BY f.embedding <=> query_embedding
        LIMIT p_top_k * 2
    ),
    bm25_search AS (
        SELECT f.id, ts_rank_cd(f.fts, plainto_tsquery('english', query_text)) AS b_score
        FROM filtered f
        WHERE f.fts @@ plainto_tsquery('english', query_text)
        ORDER BY b_score DESC
        LIMIT p_top_k * 2
    ),
    combined AS (
        SELECT
            COALESCE(v.id, b.id) AS id,
            COALESCE(v.v_score, 0.0) AS v_score,
            COALESCE(b.b_score, 0.0) AS b_score
        FROM vector_search v
        FULL OUTER JOIN bm25_search b ON v.id = b.id
    )
    SELECT
        e.id,
        e.benefit_id,
        e.source_type,
        e.source_id,
        e.chunk_type,
        e.chunk_text,
        c.v_score,
        c.b_score,
        (p_vector_weight * c.v_score + p_bm25_weight * c.b_score) AS hybrid_score,
        e.metadata
    FROM combined c
    JOIN kg_embeddings e ON e.id = c.id
    ORDER BY hybrid_score DESC
    LIMIT p_top_k;
END;
$$ LANGUAGE plpgsql STABLE;

-- =============================================================================
-- TRIGGERS
-- =============================================================================

CREATE OR REPLACE FUNCTION kg_set_updated_at()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER kg_benefits_set_updated_at
    BEFORE UPDATE ON kg_benefits
    FOR EACH ROW EXECUTE FUNCTION kg_set_updated_at();

CREATE TRIGGER kg_rules_set_updated_at
    BEFORE UPDATE ON kg_eligibility_rules
    FOR EACH ROW EXECUTE FUNCTION kg_set_updated_at();
