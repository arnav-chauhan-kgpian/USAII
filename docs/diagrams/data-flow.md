# Data Flow Architecture

## 1. Complete Citizen Journey Data Flow

```mermaid
flowchart TD
    START([Citizen visits Sentinel]) --> REGISTER

    subgraph AUTH["Phase 0: Authentication"]
        REGISTER[Register / Login]
        SESSION[Session Created — JWT tokens]
        REGISTER --> SESSION
    end

    subgraph INTAKE["Phase 1: Intake — Life Situation Understanding"]
        CHAT_START[Start Conversation]
        INTAKE_AGENT[Intake Agent — GPT-4.1]
        PROFILE_BUILD[Build Citizen Profile incrementally]
        COMPLETENESS{Profile 70%+ complete?}
        CHAT_START --> INTAKE_AGENT --> PROFILE_BUILD --> COMPLETENESS
        COMPLETENESS -- No --> INTAKE_AGENT
    end

    subgraph ELIG["Phase 2: Eligibility Determination"]
        EMBED_QUERY[Embed citizen profile]
        RAG_SEARCH[RAG: Search benefit_embeddings — top-20]
        RERANK[Rerank to top-5]
        ELIG_AGENT[Eligibility Agent — GPT-4.1 + rules context]
        DECISION_STRUCT[Structured Decision per program]
        CONFIDENCE{Confidence score?}
        AUTO_RESULT[Display Results to Citizen]
        SOFT_REVIEW[Queue: soft review]
        HARD_REVIEW[Queue: hard review — urgent]

        EMBED_QUERY --> RAG_SEARCH --> RERANK --> ELIG_AGENT --> DECISION_STRUCT --> CONFIDENCE
        CONFIDENCE -- ">=0.85" --> AUTO_RESULT
        CONFIDENCE -- "0.60-0.85" --> SOFT_REVIEW --> AUTO_RESULT
        CONFIDENCE -- "<0.60" --> HARD_REVIEW --> AUTO_RESULT
    end

    subgraph DOCS["Phase 3: Document Collection"]
        DOC_CHECKLIST[AI generates document checklist]
        CITIZEN_UPLOAD[Citizen uploads documents]
        OCR_EXTRACT[GPT-4.1 Vision — Extract fields]
        VALIDATE[Validate against profile]
        DOC_STATUS{All docs verified?}

        DOC_CHECKLIST --> CITIZEN_UPLOAD --> OCR_EXTRACT --> VALIDATE --> DOC_STATUS
        DOC_STATUS -- No --> CITIZEN_UPLOAD
    end

    subgraph FILING["Phase 4: Application Filing"]
        AUTOFILL[Filing Agent — Auto-fill application]
        CITIZEN_REVIEW[Citizen reviews prefilled form]
        MISSING{Missing fields?}
        FIX_MISSING[AI guides citizen to fill gaps]
        SUBMIT[Submit Application]
        CONFIRM[Confirmation + reference number]

        AUTOFILL --> CITIZEN_REVIEW --> MISSING
        MISSING -- Yes --> FIX_MISSING --> CITIZEN_REVIEW
        MISSING -- No --> SUBMIT --> CONFIRM
    end

    SESSION --> CHAT_START
    COMPLETENESS -- Yes --> EMBED_QUERY
    AUTO_RESULT --> DOC_CHECKLIST
    DOC_STATUS -- Yes --> AUTOFILL
```

---

## 2. API Request Data Flow

```mermaid
flowchart LR
    CLIENT[Client — Next.js] --> PROXY[Next.js API Route — thin proxy]
    PROXY --> MIDDLEWARE

    subgraph API["FastAPI"]
        MIDDLEWARE[JWT Auth + Rate Limiter + Audit Logger]
        ROUTER[Router]
        SERVICE[Service Layer]
        MIDDLEWARE --> ROUTER --> SERVICE
    end

    subgraph AI_LAYER["AI Layer"]
        GRAPH[LangGraph Graph]
        LLM[GPT-4.1]
        TOOLS[LangChain Tools]
        GRAPH --> LLM
        GRAPH --> TOOLS
    end

    subgraph PERSISTENCE["Persistence"]
        PG[(PostgreSQL)]
        VECTOR[(pgvector)]
        CACHE[(Redis)]
        STORAGE[(Supabase)]
    end

    SERVICE --> AI_LAYER
    SERVICE --> PERSISTENCE
    AI_LAYER --> PERSISTENCE
    SERVICE -- "SSE stream" --> CLIENT
```

---

## 3. Frontend State Management

```mermaid
flowchart TD
    subgraph Zustand["Zustand Stores"]
        AUTH_STORE[authStore — user, tokens, role]
        CITIZEN_STORE[citizenStore — profile, completeness]
        CONV_STORE[conversationStore — messages, phase, state]
        BENEFIT_STORE[benefitStore — eligibility results]
        APP_STORE[applicationStore — drafts, status]
        DOC_STORE[documentStore — uploads, verification]
    end

    subgraph TanStack["TanStack Query Cache"]
        Q_PROFILE[useProfile]
        Q_CONV[useConversation]
        Q_ELIG[useEligibility]
        Q_APPS[useApplications]
        Q_DOCS[useDocuments]
    end

    Q_PROFILE --> CITIZEN_STORE
    Q_CONV --> CONV_STORE
    Q_ELIG --> BENEFIT_STORE
    Q_APPS --> APP_STORE
    Q_DOCS --> DOC_STORE
```

---

## 4. AI State Machine (LangGraph)

```mermaid
stateDiagram-v2
    [*] --> Routing : message received

    Routing --> Intake : intent = INTAKE
    Routing --> Eligibility : intent = ELIGIBILITY
    Routing --> Document : intent = DOCUMENT
    Routing --> Filing : intent = FILING

    state Intake {
        [*] --> ExtractFields
        ExtractFields --> UpdateProfile
        UpdateProfile --> CheckCompleteness
        CheckCompleteness --> [*]
    }

    state Eligibility {
        [*] --> EmbedQuery
        EmbedQuery --> RAGSearch
        RAGSearch --> DetermineEligibility
        DetermineEligibility --> CheckConfidence
        CheckConfidence --> AutoDecision : confidence >= 0.85
        CheckConfidence --> EscalateReview : confidence < 0.85
        AutoDecision --> [*]
        EscalateReview --> [*]
    }

    state Document {
        [*] --> GenerateChecklist
        GenerateChecklist --> RequestUpload
        RequestUpload --> ExtractOCR
        ExtractOCR --> ValidateDocument
        ValidateDocument --> [*]
    }

    state Filing {
        [*] --> AutofillApplication
        AutofillApplication --> IdentifyGaps
        IdentifyGaps --> ReadyToSubmit : no gaps
        IdentifyGaps --> FillGaps : gaps exist
        FillGaps --> IdentifyGaps
        ReadyToSubmit --> [*]
    }

    Intake --> Routing : continue
    Eligibility --> Routing : continue
    Document --> Routing : continue
    Filing --> Routing : continue
```
