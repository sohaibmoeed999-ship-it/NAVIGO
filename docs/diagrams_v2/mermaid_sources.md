# NAVIGO SRS v2.0 — Mermaid Diagram Sources

This file contains the Mermaid source definitions corresponding to the 12 rendered PNG diagrams in `docs/diagrams_v2/`.

## Figure 1 — System Context Diagram
```mermaid
flowchart LR
    S["Pakistani Student (Bachelor's / Master's)"] -->|HTTPS / JWT| FE["Next.js Web Frontend"]
    A["NAVIGO Data Admin"] -->|Audit & Review| FE
    FE -->|REST JSON /api/v1| API["FastAPI Backend"]
    API -->|SQL + RLS| DB[("PostgreSQL 16+")]
    API -->|Signed URLs| S3[("AES-256 Document Vault")]
    API -->|Release 2: Semantic Search| VDB[("RAG Vector DB")]
    VDB -->|Retrieved Chunks Only| LLM["Citation-Grounded LLM (Release 2)"]
    BOTS["4-Bot Scraper Pipeline"] -->|SHA-256 Diff + Excel Staging| XLS["navigo_master_data.xlsx"]
    XLS -->|Curated Load| DB
    XLS -->|Incremental Sync| VDB
    BOTS -.->|Polite HTTP + robots.txt| EXT["DAAD API, 50 .de Portals, pakistan.diplo.de, HEC, IBCC, MOFA"]
```

## Figure 2 — Use Case Diagram
```mermaid
flowchart LR
    Student((Pakistani Student))
    Admin((Data Administrator))
    subgraph NAVIGO["NAVIGO Platform"]
        UC01["UC-01: Register & Onboard Profile"]
        UC02["UC-02: Search Universities & Programmes"]
        UC03["UC-03: Discover Scholarships"]
        UC04["UC-04: Convert Grade (Bavarian Formula)"]
        UC05["UC-05: Calculate Blocked Account"]
        UC06["UC-06: View Conditional Document Procedures"]
        UC07["UC-07: Manage Personal Journey & Checklist"]
        UC08["UC-08: Upload & Track Documents (Vault)"]
        UC09["UC-09: Ask AI Assistant (Release 2)"]
        UC10["UC-10: View Mission & Visa Rules"]
        UC11["UC-11: Monitor Scraper Health & Logs"]
        UC12["UC-12: Manage Curated Baseline & Regulatory Values"]
    end
    Student --> UC01 & UC02 & UC03 & UC04 & UC05 & UC06 & UC07 & UC08 & UC09 & UC10
    Admin --> UC11 & UC12
```

## Figure 3 — Entity-Relationship Diagram (Logical Data Model)
```mermaid
erDiagram
    USERS ||--|| USER_PROFILES : has
    USERS ||--o{ USER_JOURNEYS : tracks
    USER_JOURNEYS ||--o{ CHECKLIST_ITEMS : contains
    USERS ||--o{ USER_DOCUMENTS : uploads
    UNIVERSITIES ||--o{ COURSES : offers
    COURSES ||--o{ ADMISSION_REQS : specifies
    SCHOLARSHIPS ||--o{ SCHOLARSHIP_ELIG : defines
    MISSIONS_PK ||--o{ VISA_RULES : governs
    PK_AUTHORITIES ||--o{ DOC_PROCEDURES : publishes
    DOC_PROCEDURES ||--o{ PROCEDURE_DEPS : depends_on
    DOCUMENT_STATE ||--o{ CHANGE_LOG : logs
    DOCUMENT_STATE ||--o{ RAG_CHUNKS : embeds
    REGULATORY_VALUES ||--o{ VISA_RULES : versions
    USERS ||--o{ AUDIT_LOG : records
```

## Figure 4 — Student Onboarding Activity Diagram
```mermaid
flowchart TD
    Start((Start)) --> Reg["Register (Email + Password)"]
    Reg --> OTP["Verify Email (6-digit OTP)"]
    OTP --> Prof["Enter Province & Qualification"]
    Prof --> Prov{"Province?"}
    Prov -->|ICT, Punjab, KP, AJK, GB| ISB["Assign German Embassy Islamabad"]
    Prov -->|Sindh, Balochistan| KHI["Assign German Consulate Karachi"]
    ISB --> Deg["Select Target Degree & Intake"]
    KHI --> Deg
    Deg --> Gen["Generate 4-Milestone Journey & Conditional Checklist"]
    Gen --> End((Dashboard Ready))
```

## Figure 5 — University & Programme Discovery Activity Diagram
```mermaid
flowchart LR
    Open["Open University Explorer"] --> Filter["Apply Filters (Degree, Lang, Field, Tuition)"]
    Filter --> Match["View Matched Programmes"]
    Match --> Detail["Inspect Programme Details & Deadlines"]
    Detail --> Ext["Open Official DAAD / .de Page"]
    Filter --> Tuition["Check Tuition Status (EU vs Non-EU)"]
    Match --> Req["Check Admission Requirements"]
    Detail --> Short["Add to Journey Shortlist"]
    Short --> Comp["Compare Shortlisted Programmes"]
    Req --> Schol["Discover Eligible Scholarships"]
    Schol --> Proof["Check Visa Financial Proof Flag"]
```

## Figure 6 — Conditional Document Procedure Activity Diagram
```mermaid
flowchart TD
    Start((Start)) --> Qual["Identify Student Qualification"]
    Qual --> Deg{"Degree Level?"}
    Deg -->|HSSC / A-Levels| B1["BISE Result (Matric / Inter)"]
    B1 --> B2["IBCC Attestation"]
    Deg -->|BS 4-Year / Master| M1["University Degree & Transcripts"]
    M1 --> M2["HEC e-Attestation"]
    B2 -->|HARD_BLOCKING| MOFA["MOFA Apostille / Attestation"]
    M2 -->|HARD_BLOCKING| MOFA
    MOFA --> PCC{"Police Certificate Required?"}
    PCC -->|Yes| PCC_Yes["Obtain Police Character Certificate"]
    PCC -->|No| PCC_No["Skip (Not Required by Default)"]
    MOFA --> App["University Application (Direct / uni-assist)"]
    App --> Fin["Sperrkonto / HEC Scholarship Proof"]
    Fin --> End((Ready for Visa Portal))
```

## Figure 7 — Personalized 4-Milestone Journey Activity Diagram
```mermaid
flowchart LR
    M1["Milestone 1: Identity & Academic Attestation"] -->|HARD_BLOCKING| M2["Milestone 2: University Applications"]
    M2 --> M3["Milestone 3: Financial Proof & Consular Visa"]
    M3 --> M4["Milestone 4: Arrival & Residence (§16b)"]
```

## Figure 8 — Authentication & Onboarding Sequence Diagram
```mermaid
sequenceDiagram
    actor Student
    participant FE as Next.js Frontend
    participant API as FastAPI Backend
    participant DB as PostgreSQL (RLS)
    Student->>FE: Register (email, password)
    FE->>API: POST /api/v1/auth/register
    API->>DB: INSERT user (Argon2id hash)
    DB-->>API: user_id
    API-->>FE: Send 6-digit OTP (10 min TTL)
    Student->>FE: Submit OTP
    FE->>API: POST /api/v1/auth/verify-otp
    API-->>FE: Set HttpOnly Secure SameSite=Lax JWT Cookie
    Student->>FE: Submit Onboarding (province, qualification)
    FE->>API: POST /api/v1/profile/onboard
    API->>DB: Map province -> mission & create 4-milestone journey
    DB-->>API: journey_id
    API-->>FE: Render Personalized Dashboard
```

## Figure 9 — Document Vault Management Sequence Diagram
```mermaid
sequenceDiagram
    actor Student
    participant FE as Frontend
    participant API as FastAPI
    participant S3 as S3 Vault (AES-256)
    participant DB as PostgreSQL
    Student->>FE: Select file (PDF/PNG/JPG <= 10 MB)
    FE->>API: POST /api/v1/vault/documents
    API->>API: Validate MIME, size, compute SHA-256, rename
    API->>S3: Upload encrypted object (AES-256)
    S3-->>API: s3_key
    API->>DB: INSERT user_documents (status=UPLOADED)
    DB-->>API: doc_id
    API-->>FE: Return doc metadata
    Student->>FE: Mark READY_FOR_PORTAL
    FE->>API: PUT /api/v1/vault/documents/{id}/status
    API->>DB: UPDATE status
    API-->>FE: Confirm updated readiness
```

## Figure 10 — RAG AI Assistant Sequence Diagram (Release 2)
```mermaid
sequenceDiagram
    actor Student
    participant FE as Frontend
    participant API as FastAPI
    participant VDB as Vector DB
    participant LLM as Grounded LLM
    Student->>FE: Ask question
    FE->>API: POST /api/v1/rag/query
    API->>API: Strip PII from query
    API->>VDB: Semantic search (top-k=5)
    VDB-->>API: Ranked chunks + source_urls + verification_status
    API->>LLM: Prompt strictly from retrieved chunks
    LLM-->>API: Grounded answer + citations
    API-->>FE: Answer + clickable source_urls + verification warnings
    FE-->>Student: Render cited response
```

## Figure 11 — Data Ingestion & Verification Pipeline
```mermaid
flowchart LR
    EXT["DAAD API, 50 .de Portals, pakistan.diplo.de, HEC/IBCC/MOFA"] --> BOTS["4-Bot Scraper Team"]
    BOTS --> HASH["SHA-256 Change Detection"]
    HASH --> XLS["Excel Staging (navigo_master_data.xlsx)"]
    XLS --> VAL["Schema Validation"]
    VAL --> ADM["Admin Review & Verification"]
    ADM --> PG["PostgreSQL Production DB"]
    ADM --> VDB["RAG Vector DB (Incremental Sync)"]
    HASH --> LOG["Change Log & Audit Trail"]
```

## Figure 12 — Pakistan → Germany Student Document Dependency Graph
```mermaid
flowchart TD
    A["[1] Signed Passport + NADRA CNIC / FRC"] --> B1["[2A] Bachelor's: BISE -> IBCC"]
    A --> B2["[2B] Master's: HEC e-Services"]
    B1 -->|HARD_BLOCKING| C["[3] MOFA Apostille / FALO"]
    B2 -->|HARD_BLOCKING| C
    C --> D1["[4A] University Application (Direct / uni-assist)"]
    C --> D2["[4B] Sperrkonto or HEC Scholarship"]
    C --> D3["[4C] Health Insurance"]
    D1 --> E["[5] Consular Services Portal -> Islamabad or Karachi"]
    D2 --> E
    D3 --> E
    E --> F["[6] Visa Issuance -> Travel -> Anmeldung (14d) -> Aufenthaltstitel (§16b)"]
```
