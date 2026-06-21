# Benefits Knowledge Layer

> **Not a vector database. Not plain RAG. A Knowledge Graph + Hybrid Retrieval Engine.**

This package is the intelligence layer that makes Sentinel smarter than every other "RAG chatbot."
It combines four complementary retrieval signals — semantic similarity, lexical match, structured filtering,
and graph traversal — and fuses them with Reciprocal Rank Fusion before reranking with a cross-encoder.

---

## Architecture

```
                              ┌──────────────────────────┐
                              │      Entity Layer        │
                              │  Benefit, Rule, Document │
                              │  Application + 5 Edge    │
                              │  Types (Pydantic)        │
                              └────────────┬─────────────┘
                                           │
            ┌──────────────────────────────┼─────────────────────────────┐
            ▼                              ▼                             ▼
┌──────────────────────┐   ┌──────────────────────────┐   ┌──────────────────────────┐
│   Graph (NetworkX)   │   │  Embeddings (pgvector)   │   │  BM25 (PostgreSQL FTS)   │
│  9 nodes per program │   │  6 chunk types / program │   │  ts_rank_cd over GIN     │
│  RELATED_TO edges    │   │  text-embedding-3-large  │   │  weighted A/B/C/D fields │
└──────────┬───────────┘   └─────────────┬────────────┘   └────────────┬─────────────┘
           │                             │                             │
           └─────────────────────────────┼─────────────────────────────┘
                                         ▼
                          ┌─────────────────────────────┐
                          │   Hybrid Retrieval Engine   │
                          │                             │
                          │  [1] Metadata filter        │
                          │  [2] Vector ANN search      │
                          │  [3] BM25 keyword search    │
                          │  [4] Reciprocal Rank Fusion │
                          │  [5] Graph expansion (1-hop)│
                          │  [6] Cross-encoder rerank   │
                          │  [7] Context compression    │
                          └──────────────┬──────────────┘
                                         ▼
                          ┌─────────────────────────────┐
                          │     Multi-Agent System      │
                          │  (Intake/Eligibility/...)   │
                          └─────────────────────────────┘
```

---

## Package layout

```
src/knowledge/
├── entities.py                 # Pydantic models for Benefit, Rule, Document, Application + Edge types
├── graph/
│   ├── benefits_graph.py       # NetworkX MultiDiGraph + typed node/edge accessors
│   └── traversal.py            # BFS expansion, document-sharing analysis
├── retrieval/
│   ├── hybrid_retriever.py     # Main HybridRetriever with 7-stage pipeline
│   ├── bm25.py                 # In-memory BM25 (fallback when DB unavailable)
│   └── filters.py              # MetadataFilter → SQL WHERE renderer
├── embeddings/
│   ├── embedder.py             # OpenAI batched embedder with caching + retry
│   └── indexer.py              # Full ingest pipeline (chunk → embed → upsert)
├── ingestion/
│   └── chunker.py              # Semantic chunking by section (6 chunk types)
├── ranking/
│   ├── reranker.py             # CrossEncoderReranker (BGE) + LLMReranker (GPT-4.1 fallback)
│   └── context_compressor.py   # Token budget + per-benefit cap + redundancy elimination
├── sql/
│   └── schema.sql              # kg_benefits, kg_eligibility_rules, kg_documents,
│                               # kg_applications, kg_edges, kg_embeddings + hybrid_search() fn
└── data/seed/
    └── seed_programs.py        # 9 production-quality program definitions
```

---

## The four entity types

| Entity | Fields | Cardinality |
|---|---|---|
| **Benefit** | program_code, name, agency, federal_or_state, state, program_type, benefit_amount, tags, alternative_names | 1 per program |
| **EligibilityRule** | rule_type, description, income_limit, age_requirement, citizenship_requirement, threshold/operator, regulatory_citation | N per Benefit |
| **DocumentRequirement** | name, document_type, required, alternatives, verification_type, expiry_window_days | N per Benefit |
| **ApplicationProcess** | steps, deadlines, online/phone/in-person availability, typical_processing_days, expedited_criteria | 1 per Benefit |

## The five edge types

```
Citizen  ──[ELIGIBLE_FOR]──→  Benefit
Benefit  ──[HAS_RULE]──────→  EligibilityRule
Benefit  ──[REQUIRES]──────→  DocumentRequirement
Benefit  ──[HAS_APPLICATION]→ ApplicationProcess
Benefit  ──[RELATED_TO]────↔  Benefit
Document ──[SUBSTITUTES]───↔  Document
```

---

## Hybrid retrieval pipeline

### [1] Metadata filter
Structured pre-filter: state, program_type, level, tags. Cuts the candidate set 10–100× before ANN.

### [2] Vector search
pgvector ANN over `kg_embeddings.embedding` (1536-dim cosine).
SQL: `1 - (embedding <=> $1)` → similarity in [0, 1].

### [3] BM25 keyword search
PostgreSQL `ts_rank_cd(fts, plainto_tsquery('english', $1))` over weighted A/B/C/D fields.
In-memory `BM25Index` as fallback for tests.

### [4] Reciprocal Rank Fusion (RRF)
```
score(d) = vector_weight × 1/(k + rank_vector(d))
         + bm25_weight   × 1/(k + rank_bm25(d))
```
Robust to score-scale differences. Default k=60, weights (0.6, 0.4).

### [5] Graph expansion
For each top hit's benefit, expand 1 hop along `RELATED_TO` edges.
Adds the overview chunk of related benefits with a discounted score.
Example: query matches SNAP → Medicaid chunks added (SNAP ↔ Medicaid edge weight 0.85).

### [6] Cross-encoder rerank
Either:
- **CrossEncoderReranker**: `BAAI/bge-reranker-base` via sentence-transformers (preferred).
- **LLMReranker**: GPT-4.1 structured-output scoring in batches (fallback, no extra model dep).

### [7] Context compression
- Caps chunks per benefit (default 3)
- Jaccard-shingle redundancy filter (threshold 0.7)
- Guarantees overview chunk for top-5 benefits
- Greedy token-budget enforcement

---

## Chunking strategy

Each benefit produces **multiple semantically-typed chunks**:

| Chunk type | What it contains | Purpose |
|---|---|---|
| `overview` | name, description, agency, value, level | "What is this?" matches |
| `eligibility` | All rules aggregated, hard vs. soft | "Who qualifies?" |
| `rule` | One chunk per rule with citation | Precise rule retrieval ("130% FPL") |
| `documents` | All required + optional documents | "What do I need?" |
| `application_process` | Steps, deadlines, channels, processing time | "How do I apply?" |
| `faq` | Synthetic Q&A pairs (e.g. "What is food stamps?") | Conversational query matching |

Each chunk is self-contained — includes program code, benefit name, level — so a search hit is interpretable without retrieving the parent.

---

## Seed data — 9 programs

| Program | Code | Type | Level |
|---|---|---|---|
| SNAP | `SNAP` | Food | Federal |
| Supplemental Security Income | `SSI` | Disability | Federal |
| Medicaid | `MEDICAID` | Healthcare | Federal |
| Children's Health Insurance | `CHIP` | Healthcare | Federal |
| Section 8 Housing Voucher | `SECTION8` | Housing | Federal |
| VA Health Care | `VA_HEALTH` | Veteran | Federal |
| Unemployment Insurance | `UI` | Unemployment | State |
| Child Care (CCDF) | `CCDF` | Child Care | Federal |
| Federal Pell Grant | `PELL` | Education | Federal |

Each program ships with 3–5 rules, 3–5 documents, 4–5-step application process, regulatory citations, and `RELATED_TO` edges with weights (e.g. SSI ↔ Medicaid weight 0.95 for auto-enrollment).

---

## Why this beats plain RAG

| Plain RAG | This system |
|---|---|
| Single similarity score | 4-signal hybrid: semantic + lexical + structured + graph |
| One chunk per page | 6 semantic chunk types per program |
| No structure | Typed graph with traversal |
| No filters | Metadata pre-filter eliminates 90%+ of candidates |
| One-shot reranking | RRF fusion + cross-encoder rerank + redundancy filter |
| Citations come from LLM | Citations come from `regulatory_citation` field in graph |
| "Related" inferred at query time | Related benefits pre-encoded as edges with weights |
| Hallucinates eligibility rules | Rules are typed records with operators + thresholds |
