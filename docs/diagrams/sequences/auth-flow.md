# Sequence Diagrams

## 1. Authentication Flow

```mermaid
sequenceDiagram
    actor Citizen
    participant Web as Next.js Web
    participant NextAuth as NextAuth.js
    participant API as FastAPI
    participant DB as PostgreSQL

    Citizen->>Web: POST /login (email, password)
    Web->>NextAuth: signIn()
    NextAuth->>API: POST /api/v1/auth/login
    API->>DB: SELECT user WHERE email = ?
    DB-->>API: user row
    API->>API: bcrypt.verify(password, hash)
    API->>API: generate JWT (access 15m + refresh 7d)
    API-->>NextAuth: { access_token, refresh_token, user }
    NextAuth->>NextAuth: create encrypted session cookie
    NextAuth-->>Web: session established
    Web-->>Citizen: redirect → /dashboard

    Note over Citizen,DB: Subsequent requests
    Citizen->>Web: GET /dashboard
    Web->>NextAuth: getServerSession()
    NextAuth-->>Web: session with access_token
    Web->>API: GET /api/v1/citizens/me (Bearer token)
    API->>API: JWT.verify(token)
    API->>DB: SELECT citizen_profile WHERE user_id = ?
    DB-->>API: profile
    API-->>Web: citizen profile
    Web-->>Citizen: render dashboard
```

---

## 2. AI Conversation Flow (Core)

```mermaid
sequenceDiagram
    actor Citizen
    participant Web as Next.js Web
    participant API as FastAPI
    participant GRAPH as LangGraph
    participant GPT as GPT-4.1
    participant VDB as pgvector
    participant DB as PostgreSQL

    Citizen->>Web: types message in chat
    Web->>API: POST /api/v1/conversations/{id}/messages
    API->>API: audit log: message received
    API->>GRAPH: invoke(state: {profile, history, message})
    
    GRAPH->>GRAPH: Router Node — classify intent
    
    alt Intent: INTAKE
        GRAPH->>GPT: extract life situation fields
        GPT-->>GRAPH: structured CitizenProfile delta
        GRAPH->>DB: UPDATE citizen_profiles SET ...
    end
    
    alt Intent: ELIGIBILITY_CHECK
        GRAPH->>VDB: embed(profile) → ANN search (top-20 rules)
        VDB-->>GRAPH: relevant benefit rules
        GRAPH->>GPT: determine eligibility with rules context
        GPT-->>GRAPH: EligibilityDecision{program, eligible, reason, confidence}
        GRAPH->>DB: INSERT eligibility_results
        
        alt confidence < 0.60
            GRAPH->>DB: INSERT human_reviews (status=pending)
            GRAPH->>API: emit: ESCALATION_REQUIRED
        end
    end
    
    GRAPH->>DB: INSERT messages (role=assistant, content, metadata)
    GRAPH->>DB: INSERT audit_logs
    GRAPH-->>API: {response, state_delta, escalation?}
    API-->>Web: SSE stream response tokens
    Web-->>Citizen: render streamed response
```

---

## 3. Document Upload Flow

```mermaid
sequenceDiagram
    actor Citizen
    participant Web as Next.js Web
    participant API as FastAPI
    participant STORAGE as Supabase Storage
    participant GRAPH as LangGraph
    participant GPT as GPT-4.1
    participant DB as PostgreSQL

    Citizen->>Web: uploads document (PDF/JPG)
    Web->>API: POST /api/v1/documents (multipart)
    API->>API: validate file type, size (<10MB)
    API->>STORAGE: upload to bucket/citizen_id/doc_type/filename
    STORAGE-->>API: { path, public_url }
    API->>DB: INSERT documents (status=processing)
    API->>GRAPH: async: validate_document(doc_id, url, expected_type)
    
    GRAPH->>GPT: extract fields from document (vision)
    GPT-->>GRAPH: ExtractedFields{name, dob, ssn_last4, issue_date, ...}
    GRAPH->>GRAPH: validate against citizen profile
    
    alt fields match profile
        GRAPH->>DB: UPDATE documents SET status=verified, extracted_fields=...
        GRAPH->>DB: UPDATE applications SET doc_checklist[type]=verified
    else fields mismatch
        GRAPH->>DB: UPDATE documents SET status=needs_review, flags=[...]
        GRAPH->>DB: INSERT human_reviews (type=document_mismatch)
    end
    
    GRAPH->>DB: INSERT audit_logs
    API-->>Web: WebSocket event: document_status_updated
    Web-->>Citizen: show verification status
```

---

## 4. Application Filing Flow

```mermaid
sequenceDiagram
    actor Citizen
    participant Web as Next.js Web
    participant API as FastAPI
    participant GRAPH as LangGraph
    participant GPT as GPT-4.1
    participant DB as PostgreSQL

    Citizen->>Web: clicks "Apply Now" for SNAP
    Web->>API: POST /api/v1/applications (benefit_id, citizen_id)
    API->>DB: INSERT applications (status=draft)
    API->>GRAPH: invoke: autofill_application(application_id, citizen_profile)
    
    GRAPH->>DB: SELECT citizen_profiles + documents + eligibility_results
    GRAPH->>GPT: map profile fields → application form fields
    GPT-->>GRAPH: ApplicationDraft{fields: {...}, confidence_per_field}
    
    GRAPH->>GRAPH: identify missing required fields
    GRAPH->>DB: UPDATE applications SET draft_data=..., missing_fields=[...]
    
    alt missing_fields is empty AND all_docs_verified
        GRAPH->>DB: UPDATE applications SET status=ready_to_submit
    else missing fields exist
        GRAPH->>DB: UPDATE applications SET status=incomplete
        GRAPH-->>API: missing_fields list
    end
    
    API-->>Web: { application, missing_fields, draft }
    Web-->>Citizen: show prefilled application + gaps
    
    Citizen->>Web: reviews + submits
    Web->>API: POST /api/v1/applications/{id}/submit
    API->>API: final validation
    API->>DB: UPDATE applications SET status=submitted, submitted_at=now()
    API->>DB: INSERT audit_logs (event=application_submitted)
    API-->>Web: confirmation
    Web-->>Citizen: "Application submitted successfully"
```

---

## 5. Human Review Flow

```mermaid
sequenceDiagram
    actor CaseWorker
    participant Web as Admin Dashboard
    participant API as FastAPI
    participant DB as PostgreSQL
    participant WS as WebSocket

    Note over DB: AI escalated case to human_reviews
    
    DB->>WS: trigger: new_review_available
    WS->>Web: push notification
    Web-->>CaseWorker: "1 new case awaiting review"
    
    CaseWorker->>Web: opens review queue
    Web->>API: GET /api/v1/reviews?status=pending
    API->>DB: SELECT human_reviews + citizen_profiles + conversations + documents
    API-->>Web: review items with full context
    Web-->>CaseWorker: render review dashboard (AI reasoning, confidence, citizen info)
    
    CaseWorker->>Web: clicks case, reviews AI decision
    CaseWorker->>Web: submits decision (approve/reject/modify + reason)
    Web->>API: POST /api/v1/reviews/{id}/decision
    API->>DB: UPDATE human_reviews SET status=completed, decision=..., reviewer_notes=...
    API->>DB: UPDATE applications SET status=approved/rejected
    API->>DB: INSERT audit_logs (event=human_decision, actor=case_worker_id)
    
    API->>API: feedback_loop: update eligibility_rules confidence weights
    
    API-->>Web: confirmation
    Web-->>CaseWorker: case resolved
    
    API->>WS: notify citizen: application_status_changed
    WS-->>Citizen: "Your application status has been updated"
```
