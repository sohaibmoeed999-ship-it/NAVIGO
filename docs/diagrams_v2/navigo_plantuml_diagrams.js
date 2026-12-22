/**
 * NAVIGO SRS v2.0 — All 12 Diagrams in PlantUML (JavaScript Module & Node.js Generator)
 *
 * Usage 1 (Import in any JS/React/Node tool):
 *   const { DIAGRAMS } = require("./navigo_plantuml_diagrams");
 *   console.log(DIAGRAMS.fig1_system_context);
 *
 * Usage 2 (Run directly with Node.js 18+ to render all 12 PNGs via PlantUML server):
 *   node navigo_plantuml_diagrams.js
 */

const fs = require("fs");
const path = require("path");
const zlib = require("zlib");
const https = require("https");

const DIAGRAMS = {
  fig1_system_context: `@startuml
title Figure 1 — NAVIGO System Context Diagram
left to right direction
skinparam shadowing false
skinparam packageStyle rectangle

actor "Pakistani Student\\n(Bachelor's / Master's)" as Student #059669
actor "NAVIGO Data\\nAdministrator" as Admin #7C3AED

rectangle "NAVIGO Platform" #EEF2FF {
  component "Next.js Frontend\\n(Responsive Web)" as FE #2563EB
  component "FastAPI Backend\\n(REST API v1)" as API #2563EB
  component "RAG AI Assistant\\n(Release 2 - Grounded)" as RAG #0F766E
  component "4-Bot Scraper\\nPipeline" as BOTS #0F766E
  database "PostgreSQL 16+\\n(RLS Isolation)" as DB #334155
  database "Vector DB\\n(pgvector - Rel 2)" as VDB #334155
  storage "AES-256 Vault\\n(S3 Storage)" as S3 #334155
}

cloud "DAAD API\\n(2,141+ Courses)" as DAAD #D97706
cloud "German Missions\\npakistan.diplo.de" as DIPLO #D97706
cloud "HEC / IBCC / MOFA\\nPakistan Authorities" as PKAUTH #D97706
cloud "50 University\\n.de Portals" as UNIS #D97706

Student --> FE : HTTPS / JWT
Admin --> FE : Audit & Review
FE --> API : REST JSON (/api/v1)
API --> DB : SQL + RLS
API --> S3 : Signed URLs
API --> RAG : Semantic Query (Rel 2)
RAG --> VDB : Top-k Chunks
BOTS --> VDB : Incremental Sync (Rel 2)
BOTS --> DB : Curated Load / Staging
BOTS ..> DAAD : Polite HTTP
BOTS ..> DIPLO : Polite HTTP
BOTS ..> PKAUTH : Polite HTTP + Fallback
BOTS ..> UNIS : Polite HTTP
@enduml`,

  fig2_use_case: `@startuml
title Figure 2 — NAVIGO Use Case Diagram
left to right direction
skinparam shadowing false

actor "Pakistani Student" as Student #059669
actor "Data Administrator" as Admin #7C3AED

rectangle "NAVIGO Platform" #EEF2FF {
  usecase "UC-01: Register &\\nOnboard Profile" as UC01
  usecase "UC-02: Search Universities\\n& Programmes" as UC02
  usecase "UC-03: Discover\\nScholarships" as UC03
  usecase "UC-04: Convert Grade\\n(Bavarian Formula)" as UC04
  usecase "UC-05: Calculate\\nBlocked Account" as UC05
  usecase "UC-06: View Conditional\\nDocument Procedures" as UC06
  usecase "UC-07: Manage Personal\\nJourney & Checklist" as UC07
  usecase "UC-08: Upload & Track\\nDocuments (Vault)" as UC08
  usecase "UC-09: Ask AI Assistant\\n(Release 2 RAG)" as UC09
  usecase "UC-10: View Mission &\\nVisa Rules" as UC10
  usecase "UC-11: Monitor Scraper\\nHealth & Logs" as UC11
  usecase "UC-12: Manage Curated\\nBaseline & Reg. Values" as UC12
}

Student --> UC01
Student --> UC02
Student --> UC03
Student --> UC04
Student --> UC05
Student --> UC06
Student --> UC07
Student --> UC08
Student --> UC09
Student --> UC10

Admin --> UC11
Admin --> UC12
@enduml`,

  fig3_er_diagram: `@startuml
title Figure 3 — NAVIGO Entity-Relationship Diagram (22 Core Entities)
skinparam shadowing false
hide circle
skinparam linetype ortho

entity "USERS" as users {
  * user_id : UUID <<PK>>
  --
  * email : VARCHAR <<UNIQUE>>
  * password_hash : VARCHAR
  * role : VARCHAR
  * is_verified : BOOLEAN
  * failed_login_count : INT
}

entity "USER_PROFILES" as profiles {
  * profile_id : UUID <<PK>>
  --
  * user_id : UUID <<FK>>
  * mission_id : VARCHAR <<FK>>
  * province : VARCHAR
  * qualification : VARCHAR
  * target_degree : VARCHAR
  * grading_scale : VARCHAR
}

entity "UNIVERSITIES" as universities {
  * university_id : VARCHAR <<PK>>
  --
  * name : VARCHAR
  * city : VARCHAR
  * federal_state : VARCHAR
  * non_eu_tuition_eur : VARCHAR
  * application_route : VARCHAR
  * official_url : VARCHAR
}

entity "COURSES" as courses {
  * course_id : VARCHAR <<PK>>
  --
  * university_id : VARCHAR <<FK>>
  * program_title : VARCHAR
  * degree_level : VARCHAR
  * teaching_language : VARCHAR
  * field_of_study : VARCHAR
}

entity "ADMISSION_REQS" as admission {
  * req_id : UUID <<PK>>
  --
  * course_id : VARCHAR <<FK>>
  * min_grade_german : DECIMAL
  * language_cefr : VARCHAR
}

entity "SCHOLARSHIPS" as scholarships {
  * scholarship_id : VARCHAR <<PK>>
  --
  * title : VARCHAR
  * provider : VARCHAR
  * country_source : VARCHAR
  * reduces_blocked_account : BOOLEAN
}

entity "SCHOLARSHIP_ELIG" as schol_elig {
  * elig_id : UUID <<PK>>
  --
  * scholarship_id : VARCHAR <<FK>>
  * degree_level : VARCHAR
  * nationality_scope : VARCHAR
}

entity "MISSIONS_PK" as missions {
  * mission_id : VARCHAR <<PK>>
  --
  * office_name : VARCHAR
  * city : VARCHAR
  * jurisdiction : VARCHAR
  * verification_status : VARCHAR
}

entity "VISA_RULES" as visa_rules {
  * rule_id : VARCHAR <<PK>>
  --
  * mission_id : VARCHAR <<FK>>
  * reg_id : UUID <<FK>>
  * topic : VARCHAR
  * effective_from : DATE
}

entity "PK_AUTHORITIES" as authorities {
  * authority_id : VARCHAR <<PK>>
  --
  * name : VARCHAR
  * category : VARCHAR
  * online_portal_url : VARCHAR
}

entity "DOC_PROCEDURES" as doc_procs {
  * proc_id : VARCHAR <<PK>>
  --
  * authority_id : VARCHAR <<FK>>
  * reg_id : UUID <<FK>>
  * qualification_scope : VARCHAR
  * is_conditional : BOOLEAN
}

entity "PROCEDURE_DEPS" as proc_deps {
  * dep_id : UUID <<PK>>
  --
  * proc_id : VARCHAR <<FK>>
  * prereq_proc_id : VARCHAR <<FK>>
  * dependency_type : VARCHAR
}

entity "USER_JOURNEYS" as journeys {
  * journey_id : UUID <<PK>>
  --
  * user_id : UUID <<FK>>
  * active_milestone : INT
  * completion_pct : DECIMAL
}

entity "CHECKLIST_ITEMS" as checklist {
  * item_id : UUID <<PK>>
  --
  * journey_id : UUID <<FK>>
  * proc_id : VARCHAR <<FK>>
  * status : VARCHAR
  * is_blocked : BOOLEAN
}

entity "USER_DOCUMENTS" as user_docs {
  * doc_id : UUID <<PK>>
  --
  * user_id : UUID <<FK>>
  * doc_category : VARCHAR
  * sha256_hash : VARCHAR
  * readiness_status : VARCHAR
}

entity "REGULATORY_VALUES" as reg_vals {
  * reg_id : UUID <<PK>>
  --
  * reg_key : VARCHAR
  * numeric_value : DECIMAL
  * effective_from : DATE
  * verification_status : VARCHAR
}

entity "DOCUMENT_STATE" as doc_state {
  * state_id : UUID <<PK>>
  --
  * bot_name : VARCHAR
  * content_hash : VARCHAR
  * verification_status : VARCHAR
}

entity "CHANGE_LOG" as change_log {
  * log_id : UUID <<PK>>
  --
  * state_id : UUID <<FK>>
  * event_type : VARCHAR
  * detected_at : TIMESTAMP
}

entity "RAG_CHUNKS" as rag_chunks {
  * chunk_id : UUID <<PK>>
  --
  * state_id : UUID <<FK>>
  * domain : VARCHAR
  * source_url : VARCHAR
}

entity "AUDIT_LOG" as audit_log {
  * audit_id : UUID <<PK>>
  --
  * user_id : UUID <<FK>>
  * action : VARCHAR
  * timestamp : TIMESTAMP
}

entity "USER_SHORTLISTS" as shortlists {
  * shortlist_id : UUID <<PK>>
  --
  * user_id : UUID <<FK>>
  * university_id : VARCHAR <<FK>>
  * course_id : VARCHAR <<FK>>
}

entity "AUTH_TOKENS" as auth_tokens {
  * token_id : UUID <<PK>>
  --
  * user_id : UUID <<FK>>
  * token_hash : VARCHAR
  * token_type : VARCHAR
  * expires_at : TIMESTAMP
}

users ||--o{ shortlists
users ||--o{ auth_tokens

users ||--|| profiles
missions ||--o{ profiles
universities ||--o{ courses
courses ||--o{ admission
scholarships ||--o{ schol_elig
missions ||--o{ visa_rules
reg_vals ||--o{ visa_rules
authorities ||--o{ doc_procs
reg_vals ||--o{ doc_procs
doc_procs ||--o{ proc_deps
users ||--o{ journeys
journeys ||--o{ checklist
doc_procs ||--o{ checklist
users ||--o{ user_docs
doc_state ||--o{ change_log
doc_state ||--o{ rag_chunks
users ||--o{ audit_log
@enduml`,

  fig4_onboarding_activity: `@startuml
title Figure 4 — Student Onboarding Activity Diagram
skinparam shadowing false

start
:Register with Email & Password;
:Verify Email (6-digit OTP, 10 min TTL);
:Enter Province & Current Qualification;

if (Province?) then (ICT, Punjab, KP, AJK, GB)
  :Assign German Embassy Islamabad;
else (Sindh, Balochistan)
  :Assign German Consulate General Karachi;
endif

:Select Target Degree (Bachelor/Master) & Intake;
:Generate 4-Milestone Journey & Conditional Checklist;
:Dashboard Ready;
stop
@enduml`,

  fig5_university_discovery_activity: `@startuml
title Figure 5 — University & Programme Discovery Activity Diagram
skinparam shadowing false

start
:Open University & Programme Explorer;
:Apply Filters (Degree, Language, Field, Tuition);
:View Matched Programmes (2,141+ Courses);

fork
  :Check EU vs Non-EU Tuition Status;
fork again
  :View Admission Requirements (CEFR / GPA);
fork again
  :Inspect Official DAAD / .de Page;
end fork

:Add Programme to Journey Shortlist;
:Compare Shortlisted Programmes;
:Discover Eligible German & Pakistani Scholarships;
:Verify Visa Financial Proof Flag (BR-007);
stop
@enduml`,

  fig6_document_procedure_activity: `@startuml
title Figure 6 — Conditional Document Procedure Activity Diagram
skinparam shadowing false

start
:Identify Student Qualification;

if (Qualification Type?) then (HSSC)
  :BISE Result (Matric / Intermediate);
  :IBCC Attestation (Versioned Fee);
elseif (A-Levels / O-Levels)
  :Cambridge / Edexcel Certificates;
  :IBCC Equivalence Certificate (Versioned Fee);
else (BS 4-Year / Master)
  :University Degree & Transcripts;
  :HEC e-Attestation (Versioned Fee);
endif

:MOFA Apostille / Attestation\\n(HARD_BLOCKING Prerequisite);

if (Police Character Certificate Requested?) then (Yes)
  :Obtain Police Clearance Certificate;
else (No - Default)
  :Skip (Not Required by Default);
endif

:University Application (Direct / uni-assist VPD);
:Sperrkonto (EUR 11,904/yr) or HEC Scholarship Proof;
:Ready for Consular Services Portal;
stop
@enduml`,

  fig7_journey_activity: `@startuml
title Figure 7 — Personalized 4-Milestone Journey Activity Diagram
skinparam shadowing false

start
:Milestone 1: Identity & Academic Attestation\\n(NADRA -> BISE/IBCC or HEC -> MOFA Apostille);
note right: Enforces HARD_BLOCKING prerequisite (BR-005)
:Milestone 2: University Applications & Admission\\n(Shortlist -> Apply -> Zulassungsbescheid);
:Milestone 3: Financial Proof & Consular Visa\\n(Sperrkonto / HEC -> Health Insurance -> digital.diplo.de -> Appointment);
:Milestone 4: Arrival & Residence Legalization\\n(Anmeldung within 14 days -> Aufenthaltstitel §16b);
stop
@enduml`,

  fig8_auth_sequence: `@startuml
title Figure 8 — Authentication & Onboarding Sequence Diagram
skinparam shadowing false

actor Student
participant "Next.js Frontend" as FE
participant "FastAPI Backend" as API
database "PostgreSQL (RLS)" as DB

Student -> FE : Register (email, password)
FE -> API : POST /api/v1/auth/register
API -> API : Hash password (Argon2id)
API -> DB : INSERT users + auth_tokens
DB --> API : user_id
API --> FE : Dispatch 6-digit OTP (10 min TTL)
FE --> Student : Prompt OTP input

Student -> FE : Submit OTP
FE -> API : POST /api/v1/auth/verify-otp
API --> FE : Set HttpOnly, Secure, SameSite=Lax JWT Cookie

Student -> FE : Submit Onboarding (province, qualification, target)
FE -> API : POST /api/v1/profile/onboard
API -> API : Map province -> mission jurisdiction (BR-002)
API -> DB : UPDATE profile + INSERT 4-milestone journey
DB --> API : journey_id
API --> FE : Return { journey, checklist, mission }
FE --> Student : Render Personalized Dashboard
@enduml`,

  fig9_doc_management_sequence: `@startuml
title Figure 9 — Document Vault Management Sequence Diagram
skinparam shadowing false

actor Student
participant "Next.js Frontend" as FE
participant "FastAPI Backend" as API
collections "S3 Vault (AES-256)" as S3
database "PostgreSQL (RLS)" as DB

Student -> FE : Select file (PDF/PNG/JPG <= 10 MB)
FE -> API : POST /api/v1/vault/documents (multipart)
API -> API : Validate MIME magic bytes & size <= 10 MB
API -> API : Compute SHA-256 hash & rename (LastName_FirstName_Category.ext)
API -> S3 : Upload encrypted object (SSE-AES256)
S3 --> API : s3_key
API -> DB : INSERT user_documents (status = UPLOADED)
DB --> API : doc_id
API --> FE : { doc_id, status: "UPLOADED" }
FE --> Student : Display document in Vault

Student -> FE : Mark as READY_FOR_PORTAL
FE -> API : PUT /api/v1/vault/documents/{doc_id}/status
API -> DB : UPDATE readiness_status (RLS verified)
DB --> API : Updated
API --> FE : { status: "READY_FOR_PORTAL" }
@enduml`,

  fig10_rag_sequence: `@startuml
title Figure 10 — RAG AI Assistant Sequence Diagram (Release 2)
skinparam shadowing false

actor Student
participant "Next.js Frontend" as FE
participant "FastAPI Backend" as API
database "Vector DB (pgvector)" as VDB
participant "Grounded LLM" as LLM

Student -> FE : Ask question ("How do I open a Sperrkonto from Lahore?")
FE -> API : POST /api/v1/rag/query { query_text, domain_filter }
API -> API : Strip any PII from query (BR-016)
API -> VDB : Semantic search (top-k = 5)
VDB --> API : Ranked chunks + source_urls + verification_status
API -> API : Check for "Verification Required" flags
API -> LLM : Prompt strictly from retrieved chunks only
LLM --> API : Grounded answer + chunk references
API -> API : Inject clickable source_urls & disclaimers
API --> FE : { answer, citations[], warnings[] }
FE --> Student : Render cited response
@enduml`,

  fig11_data_ingestion_pipeline: `@startuml
title Figure 11 — Data Ingestion & Verification Pipeline
skinparam shadowing false
left to right direction

package "Official External Sources" {
  [DAAD API (2,141 Courses)] as DAAD
  [50 University .de Portals] as UNIS
  [pakistan.diplo.de] as DIPLO
  [HEC / IBCC / MOFA] as PK
}

package "Collection & Staging" {
  [4-Bot Scraper Team] as BOTS
  [SHA-256 Change Detection] as HASH
  [Excel Staging\\nnavigo_master_data.xlsx] as XLS
  [Schema Validation] as VAL
  [Admin Review & Verification] as ADM
}

package "Production Stores" {
  database "PostgreSQL\\nProduction DB" as PG
  database "RAG Vector DB\\n(Incremental Sync)" as VDB
  [Change Log & Audit Trail] as LOG
  [Curated Baseline (.yaml)] as YAML
}

DAAD --> BOTS
UNIS --> BOTS
DIPLO --> BOTS
PK --> BOTS

BOTS --> HASH
HASH --> XLS
HASH --> LOG
XLS --> VAL
VAL --> ADM
ADM --> PG
ADM --> VDB
YAML --> ADM
@enduml`,

  fig12_dependency_graph: `@startuml
title Figure 12 — Pakistan -> Germany Student Document Dependency Graph
skinparam shadowing false

rectangle "[1] Signed Passport + NADRA CNIC / FRC" as N1 #0B132B;text:white
rectangle "[2A] Bachelor's: BISE -> IBCC\\n(PKR 1,200/doc)" as N2A #059669;text:white
rectangle "[2B] Master's: HEC e-Services\\n(Rs. 3,000/doc)" as N2B #0F766E;text:white
rectangle "[3] MOFA Apostille / FALO\\n(HARD_BLOCKING Prerequisite)" as N3 #DC2626;text:white
rectangle "[4A] University Application\\n(Direct / uni-assist VPD)" as N4A #2563EB;text:white
rectangle "[4B] Sperrkonto (EUR 11,904/yr)\\nor HEC Scholarship" as N4B #D97706;text:white
rectangle "[4C] Health Insurance" as N4C #7C3AED;text:white
rectangle "[5] Consular Services Portal\\n(digital.diplo.de/studium)\\n-> Islamabad or Karachi (EUR 75)" as N5 #1D4ED8;text:white
rectangle "[6] Visa Issuance -> Travel\\n-> Anmeldung (14d) -> Aufenthaltstitel (§16b)" as N6 #0B132B;text:white

N1 --> N2A
N1 --> N2B
N2A --> N3 : HARD_BLOCKING
N2B --> N3 : HARD_BLOCKING
N3 --> N4A
N3 --> N4B
N3 --> N4C
N4A --> N5
N4B --> N5
N4C --> N5
N5 --> N6
@enduml`,
};

/**
 * Encode PlantUML text using standard deflate + PlantUML custom base64 alphabet.
 * Zero external npm dependencies required.
 */
function encodePlantUML(text) {
  const deflated = zlib.deflateRawSync(Buffer.from(text, "utf8"));
  const alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_";
  let res = "";
  for (let i = 0; i < deflated.length; i += 3) {
    const b1 = deflated[i];
    const b2 = i + 1 < deflated.length ? deflated[i + 1] : 0;
    const b3 = i + 2 < deflated.length ? deflated[i + 2] : 0;
    const c1 = b1 >> 2;
    const c2 = ((b1 & 0x3) << 4) | (b2 >> 4);
    const c3 = ((b2 & 0xf) << 2) | (b3 >> 6);
    const c4 = b3 & 0x3f;
    res += alphabet[c1] + alphabet[c2] + alphabet[c3] + alphabet[c4];
  }
  return res;
}

/**
 * Generate a PlantUML server PNG URL for any diagram key.
 */
function getPlantUMLUrl(diagramCode, format = "png") {
  return `https://www.plantuml.com/plantuml/${format}/${encodePlantUML(diagramCode)}`;
}

/**
 * Download PNGs for all 12 diagrams into ./plantuml_rendered/ when run directly.
 */
async function renderAllToFolder(outDir = path.join(__dirname, "plantuml_rendered")) {
  fs.mkdirSync(outDir, { recursive: true });
  for (const [name, puml] of Object.entries(DIAGRAMS)) {
    const url = getPlantUMLUrl(puml, "png");
    const outPath = path.join(outDir, `${name}.png`);
    await new Promise((resolve, reject) => {
      https.get(url, (res) => {
        if (res.statusCode !== 200) {
          reject(new Error(`HTTP ${res.statusCode} for ${name}`));
          return;
        }
        const file = fs.createWriteStream(outPath);
        res.pipe(file);
        file.on("finish", () => file.close(() => {
          console.log(`✓ Rendered ${name}.png`);
          resolve();
        }));
      }).on("error", reject);
    });
  }
}

module.exports = { DIAGRAMS, encodePlantUML, getPlantUMLUrl, renderAllToFolder };

if (require.main === module) {
  renderAllToFolder().catch((err) => {
    console.error("Render error:", err.message);
    process.exit(1);
  });
}
