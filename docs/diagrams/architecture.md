# System Architecture Diagrams

## 1. High-Level System Architecture

```mermaid
graph TB
    subgraph Client["Client Layer"]
        CITIZEN[Citizen Browser]
        CASEWORKER[Case Worker Browser]
    end

    subgraph Web["apps/web — Next.js 15"]
        PAGES[App Router Pages]
        APIROUTES[Next.js API Routes<br/>thin proxy layer]
        STORES[Zustand Stores]
        PAGES --> STORES
        PAGES --> APIROUTES
    end

    subgraph API["apps/api — FastAPI"]
        ROUTER[API Routers]
        SERVICES[Service Layer]
        MIDDLEWARE[Auth + Audit Middleware]
        ROUTER --> SERVICES
        MIDDLEWARE --> ROUTER
    end

    subgraph AI["packages/ai — LangGraph"]
        ORCHESTRATOR[LangGraph Orchestrator]
        INTAKE[Intake Agent]
        ELIG[Eligibility Agent]
        DOC[Document Agent]
        FILING[Filing Agent]
        ESCALATION[Escalation Agent]
        ORCHESTRATOR --> INTAKE
        ORCHESTRATOR --> ELIG
        ORCHESTRATOR --> DOC
        ORCHESTRATOR --> FILING
        ORCHESTRATOR --> ESCALATION
    end

    subgraph Data["Data Layer"]
        PG[(PostgreSQL 16<br/>+ pgvector)]
        REDIS[(Redis<br/>Cache + Jobs)]
        STORAGE[(Supabase Storage<br/>Documents)]
    end

    subgraph External["External Services"]
        GPT41[OpenAI GPT-4.1]
        EMBED[OpenAI Embeddings<br/>text-embedding-3-large]
    end

    CITIZEN --> Web
    CASEWORKER --> Web
    Web --> API
    API --> AI
    AI --> External
    API --> Data
    AI --> Data
```

---

## 2. AI Pipeline Architecture

```mermaid
graph LR
    subgraph Input
        MSG[User Message]
        PROFILE[Citizen Profile]
        HISTORY[Conversation History]
    end

    subgraph LangGraph["LangGraph State Machine"]
        ROUTER_NODE{Router Node<br/>Classify Intent}
        
        subgraph IntakeFlow["Intake Flow"]
            INTAKE_NODE[Intake Agent<br/>Extract life situation fields]
            PROFILE_UPDATE[Update Citizen Profile]
        end
        
        subgraph EligFlow["Eligibility Flow"]
            RAG_RETRIEVE[RAG Retriever<br/>Fetch relevant rules]
            RERANK[Reranker<br/>Top-K rules]
            ELIG_NODE[Eligibility Agent<br/>Determine eligibility]
            EXPLAIN_NODE[Explainability Agent<br/>Generate reasoning]
        end
        
        subgraph DocFlow["Document Flow"]
            DOC_CHECK[Document Checker<br/>What's needed?]
            DOC_VALIDATE[Document Validator<br/>OCR + extraction]
        end
        
        subgraph FilingFlow["Filing Flow"]
            AUTOFILL[Auto-fill Agent<br/>Populate application]
            REVIEW_GATE{Confidence<br/>Gate}
            HUMAN_Q[Human Review Queue]
        end
        
        AUDIT[Audit Logger<br/>Every node logs]
    end

    subgraph Output
        RESPONSE[AI Response]
        DECISION[Eligibility Decision]
        AUDIT_LOG[Audit Entry]
    end

    MSG --> ROUTER_NODE
    PROFILE --> ROUTER_NODE
    HISTORY --> ROUTER_NODE
    ROUTER_NODE --> IntakeFlow
    ROUTER_NODE --> EligFlow
    ROUTER_NODE --> DocFlow
    ROUTER_NODE --> FilingFlow
    IntakeFlow --> AUDIT
    EligFlow --> AUDIT
    DocFlow --> AUDIT
    FilingFlow --> AUDIT
    REVIEW_GATE -- "<0.8 confidence" --> HUMAN_Q
    REVIEW_GATE -- "≥0.8 confidence" --> RESPONSE
    AUDIT --> AUDIT_LOG
```

---

## 3. RAG Pipeline

```mermaid
graph TD
    subgraph Ingestion["Benefit Rules Ingestion (offline)"]
        RULES[Benefit Rules<br/>PDF / JSON / Regulation text]
        CHUNK[Chunker<br/>512 tokens + overlap]
        EMBED_INGEST[Embedder<br/>text-embedding-3-large]
        PG_VECTOR[(pgvector<br/>benefit_embeddings)]
        RULES --> CHUNK --> EMBED_INGEST --> PG_VECTOR
    end

    subgraph Query["Query Time (online)"]
        Q_TEXT[Citizen Profile + Query]
        Q_EMBED[Query Embedder]
        ANN[ANN Search<br/>pgvector cosine similarity<br/>top-20]
        RERANK2[Cross-encoder Reranker<br/>top-5]
        RULES_CONTEXT[Rules Context]
        ELIG_LLM[GPT-4.1<br/>Eligibility Determination]
        DECISION2[Structured Decision<br/>+ Reasoning]

        Q_TEXT --> Q_EMBED --> ANN
        ANN --> RERANK2 --> RULES_CONTEXT
        RULES_CONTEXT --> ELIG_LLM
        Q_TEXT --> ELIG_LLM
        ELIG_LLM --> DECISION2
    end

    PG_VECTOR --> ANN
```

---

## 4. Human Review Escalation Architecture

```mermaid
graph TD
    AI_DECISION{AI Confidence<br/>Score}
    
    HIGH["≥0.85<br/>Auto-approve"]
    MEDIUM["0.60–0.85<br/>Soft review"]
    LOW["<0.60<br/>Hard review"]
    
    NOTIFY_CW[Notify Case Worker<br/>via WebSocket]
    REVIEW_QUEUE[(human_reviews table)]
    
    CW_DASHBOARD[Case Worker Dashboard]
    CW_DECISION{Case Worker<br/>Decision}
    
    APPROVE[Approve + Reason]
    REJECT[Reject + Reason]
    MODIFY[Modify + Reason]
    
    LEARN[Feedback Loop<br/>Update rule weights]
    FINAL_AUDIT[Audit Log Entry<br/>human_reviews + audit_logs]

    AI_DECISION --> HIGH
    AI_DECISION --> MEDIUM
    AI_DECISION --> LOW
    MEDIUM --> REVIEW_QUEUE
    LOW --> REVIEW_QUEUE
    REVIEW_QUEUE --> NOTIFY_CW
    NOTIFY_CW --> CW_DASHBOARD
    CW_DASHBOARD --> CW_DECISION
    CW_DECISION --> APPROVE
    CW_DECISION --> REJECT
    CW_DECISION --> MODIFY
    APPROVE --> LEARN
    REJECT --> LEARN
    MODIFY --> LEARN
    LEARN --> FINAL_AUDIT
    HIGH --> FINAL_AUDIT
```

---

## 5. Authentication Architecture

```mermaid
graph LR
    subgraph Frontend
        LOGIN[Login Page]
        NEXTAUTH[NextAuth.js v5]
        PROTECTED[Protected Routes<br/>Middleware]
    end

    subgraph Backend
        AUTH_ROUTER[/api/v1/auth/*]
        JWT_MIDDLEWARE[JWT Middleware]
        USER_SERVICE[User Service]
    end

    subgraph DB
        USERS[(users table)]
    end

    LOGIN -- "email + password" --> NEXTAUTH
    NEXTAUTH -- "POST /auth/login" --> AUTH_ROUTER
    AUTH_ROUTER --> USER_SERVICE
    USER_SERVICE --> USERS
    AUTH_ROUTER -- "access_token + refresh_token" --> NEXTAUTH
    NEXTAUTH -- "session cookie" --> PROTECTED
    PROTECTED -- "Bearer token" --> JWT_MIDDLEWARE
    JWT_MIDDLEWARE -- "decoded user" --> AUTH_ROUTER
```
