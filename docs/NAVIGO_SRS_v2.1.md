# NAVIGO — Software Requirements Specification (SRS) v2.1

**Tagline:** *From Plans to Possibilities*

| Document Metadata | Value |
| :--- | :--- |
| **Document Title** | NAVIGO — Software Requirements Specification (SRS) |
| **Version** | 2.1 (Post-Audit Hardened Baseline) |
| **Date** | November 30, 2026 |
| **Standard** | IEEE Std 830-1998 (IEEE Recommended Practice for Software Requirements Specifications) |
| **Project Identity** | NAVIGO (Historically initiated as *AI Embassy*) |
| **Target Corridor (Release 1)** | Pakistan → Germany — Higher Education (Bachelor's & Master's, § 16b *AufenthG*) |
| **Development Context** | Four-member university startup / engineering team |
| **Operating Model** | 100% Self-Service Digital Platform (Zero Consultancy / Zero Agency Services) |

### Version History

| Version | Date | Author / Role | Summary of Significant Changes |
| :--- | :--- | :--- | :--- |
| **1.0** | 2026-11-30 | Initial Engineering Baseline | First IEEE 830 draft covering 8 modules, 4 diagrams, and RAG-in-MVP scope. |
| **2.0** | 2026-11-30 | Principal Requirements Engineer | Decomposed into 11 atomic modules, extracted 16 Business Rules, deferred RAG to Release 2, versioned regulatory values, expanded to 12 diagrams, added RTM & Open Decisions. |
| **2.1** | 2026-11-30 | Independent Audit & Hardening | Resolved 14 audit findings: added `FR-AUTH-005` (RBAC) & `FR-AUTH-006` (GDPR export/delete); fixed A-Levels IBCC Equivalence path (`BR-004`, `FR-DOC-002`, `fig6`); added `USER_SHORTLISTS` & `AUTH_TOKENS` (22 entities); fixed vault filename collision (`FR-VLT-001`); aligned `FR-UNI-002` comparison, `FR-PROG-001` baseline wording, and `fig1`/`fig3`/`fig8`; escalated RLS decision (`DEC-06`). |

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Overall Description & Release Strategy](#2-overall-description--release-strategy)
3. [Business Rules](#3-business-rules)
4. [Functional Requirements (11 Product Modules)](#4-functional-requirements-11-product-modules)
5. [Non-Functional Requirements](#5-non-functional-requirements)
6. [External Interface Requirements](#6-external-interface-requirements)
7. [Data Requirements & Logical Data Model](#7-data-requirements--logical-data-model)
8. [Use Case Specifications](#8-use-case-specifications)
9. [System Constraints, Assumptions & Dependencies](#9-system-constraints-assumptions--dependencies)
10. [Risk Register](#10-risk-register)
11. [Acceptance Criteria & Verification Plan](#11-acceptance-criteria--verification-plan)
12. [Three-Stage Release Roadmap](#12-three-stage-release-roadmap)
13. [Verified Official Citations & References](#13-verified-official-citations--references)
14. [Glossary & Appendices](#14-glossary--appendices)

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS v2.0) defines the complete, testable, and implementation-ready requirements for **NAVIGO** (*From Plans to Possibilities*). It supersedes SRS v1.0 by resolving scope ambiguities, removing unverified enterprise-scale assumptions, separating deterministic MVP capabilities from Release 2 AI capabilities, formalizing conditional document procedures, and establishing strict traceability across business rules, functional requirements, data entities, use cases, and acceptance tests.

This document serves as the primary engineering contract for the four-member development team and as an academically defensible specification for university evaluation.

### 1.2 Product Philosophy & Identity
NAVIGO is a **self-service Global Mobility Intelligence Platform** initially built for Pakistani students pursuing higher education (Bachelor's and Master's degrees) in Germany. Historically conceptualized under the working name *AI Embassy*, the platform has been unified under the **NAVIGO** brand.

NAVIGO's core value rests on structured, verified, source-transparent information and conditional student workflows—not on an isolated AI wrapper. Specifically:
- NAVIGO **is** a centralized intelligence platform combining verified university/course data, scholarship eligibility, Pakistani attestation procedures, German consular rules, financial calculators, and personalized journey tracking.
- NAVIGO **is NOT** a generic LLM chatbot, a visa agency, a legal consultancy, an official government or university portal, or a document-issuing authority.

### 1.3 Scope

#### 1.3.1 In Scope (Pakistan → Germany: Bachelor's & Master's)
- **Student Onboarding & Profile Management:** Registration, email verification, academic background capture, and automatic consular jurisdiction mapping.
- **University & Programme Discovery:** Search and filtering across curated German universities and multi-discipline Bachelor's and Master's programmes, with tuition and application route visibility.
- **Scholarship Discovery & Financial Proof Guidance:** German and Pakistani scholarship listings with explicit visa financial-proof compliance indicators.
- **Conditional Pakistani Document & Authority Intelligence:** Step-by-step, dependency-aware procedures for BISE, IBCC, HEC, MOFA, NADRA, and conditional Police Character Certificates.
- **German Embassy, Consulate & Visa Guidance:** Jurisdiction-specific mission profiles (Islamabad, Karachi, Lahore, Quetta), Consular Services Portal (`digital.diplo.de/studium`) rules, and versioned statutory financial thresholds.
- **Self-Service Calculators:** Modified Bavarian Grade Converter and Blocked Account (*Sperrkonto*) Financial Calculator.
- **Personalized Journey & Document Vault:** Conditional 4-milestone checklist with dependency enforcement and encrypted student-owned document storage.
- **Administrative Data Management & Verification:** Curated baseline management, Excel staging (`navigo_master_data.xlsx`), SHA-256 change monitoring, and explicit verification status tracking.
- **Citation-Grounded AI Assistant (Release 2):** Retrieval-Augmented Generation (RAG) Q&A strictly grounded in verified NAVIGO corpus chunks.

#### 1.3.2 Out of Scope
NAVIGO explicitly **does NOT**:
- Issue, manufacture, certify, or legalise official academic or civil documents.
- Replace HEC, IBCC, MOFA, NADRA, *uni-assist*, German universities, or German diplomatic missions.
- Guarantee university admission, scholarship award, or visa approval.
- Submit official university or visa applications on behalf of users.
- Provide licensed immigration representation or paid human visa-agent services.
- Present estimated processing times as guaranteed official SLA commitments.
- Claim live API integrations with institutions that only publish public HTML webpages.
- Present APS (Akademische Prüfstelle) Pakistan as a requirement (Pakistan has no APS office).

---

## 2. Overall Description & Release Strategy

### 2.1 Product Perspective & System Context
NAVIGO operates as a modular web application backed by a relational database, an encrypted object store for student documents, and an auditable data ingestion pipeline. In **Release 1 (MVP)**, all student-facing intelligence is deterministic and powered by the curated and validated relational database. In **Release 2**, automated scraper scheduling and a citation-grounded RAG AI Assistant are activated on top of the verified data foundation.

![Figure 1 — NAVIGO System Context Diagram](diagrams_v2/fig1_system_context.png)

### 2.2 User Classes & Characteristics
| User Class ID | Role | Characteristics & Primary Needs |
| :--- | :--- | :--- |
| **UCLS-01** | **Pakistani Bachelor's Applicant** | Holds HSSC (FSc/ICS/FA) or A-Levels. Needs BISE → IBCC → MOFA attestation sequencing, *Studienkolleg* vs. direct entry clarity, Bavarian grade conversion, and Bachelor's programme discovery. |
| **UCLS-02** | **Pakistani Master's Applicant** | Holds a 4-year Bachelor's (16-year education) or Master's degree. Needs HEC e-Services → MOFA Apostille sequencing, DAAD/HEC scholarship discovery, *uni-assist* vs. direct portal routing, *Sperrkonto* planning, and Consular Services Portal guidance. |
| **UCLS-03** | **NAVIGO Data Administrator** | Team member responsible for maintaining curated YAML baselines, reviewing Excel staging outputs (`navigo_master_data.xlsx`), resolving `Verification Required` flags, and updating versioned regulatory values. |

### 2.3 Operating Environment (Realistic 4-Member Team Baseline)
- **Frontend:** Next.js 14+ (App Router), TypeScript, Tailwind CSS; responsive across mobile, tablet, and desktop browsers.
- **Backend API:** Python 3.11+, FastAPI, Uvicorn ASGI, SQLAlchemy 2.0, Alembic migrations.
- **Primary Database:** PostgreSQL 16+ with Row-Level Security (RLS) for student data isolation.
- **Document Storage:** S3-compatible object storage with server-side AES-256 encryption and presigned URLs.
- **Data Pipeline (Implemented & Staged):** Python 3.11+ (`requests`, `beautifulsoup4`, `pandas`, `openpyxl`, `PyYAML`), SQLite/PostgreSQL change tracking (`ChangeTracker`), Excel staging (`navigo_master_data.xlsx`).
- **Vector Store & LLM (Release 2):** `pgvector` (or Qdrant) and an external LLM API accessed strictly without user PII.

### 2.4 Staged Release Philosophy
To ensure a four-member student team delivers a reliable working product rather than an over-engineered prototype:
- **Release 1 (MVP):** Delivers the complete deterministic platform—authentication, onboarding, university/course/scholarship search, conditional document guides, mission routing, calculators, 4-milestone journey, encrypted vault, and admin data management.
- **Release 2 (Intelligent Layer):** Adds the citation-grounded RAG AI Assistant, automated cron scheduling for the 4-bot scraper pipeline, and incremental vector synchronization.
- **Release 3 (Expansion):** Adds additional destination corridors, PWA/mobile optimizations, and advanced analytics.

---

## 3. Business Rules

Business rules define institutional, legal, and domain policies independent of UI or implementation mechanics. All functional requirements must enforce these rules.

| Rule ID | Category | Rule Statement | Source / Rationale |
| :--- | :--- | :--- | :--- |
| **BR-001** | **No APS Pakistan** | NAVIGO shall never display APS (*Akademische Prüfstelle*) certification as a requirement for Pakistani applicants, as Pakistan has no APS office. | German Missions Pakistan (`pakistan.diplo.de`) |
| **BR-002** | **Jurisdiction Mapping** | Applicants residing in ICT, Punjab, Khyber Pakhtunkhwa, Gilgit-Baltistan, or AJK shall map to **German Embassy Islamabad**. Applicants residing in Sindh or Balochistan shall map to **German Consulate General Karachi**. | `pakistan.diplo.de/pk-en/vertretungen` |
| **BR-003** | **Honorary Consul Limits** | **German Honorary Consul Lahore** serves Lahore and Sargodha divisions only for blocked-account signature attestations and certified study copies; it does **not** process visas, passports, marriage documents, or German translation attestations. **Quetta Honorary Consul** is flagged `Verification Required` and refers student visa/blocked-account matters to Karachi. | `pakistan.diplo.de/pk-en/vertretungen/honorarkonsuln` |
| **BR-004** | **Conditional Attestation Path** | Secondary HSSC certificates (Matric/SSC, Inter/HSSC) require **BISE → IBCC → MOFA**. British-system **O-Levels / A-Levels** (Cambridge/Edexcel) require **IBCC Equivalence Certificate → MOFA** (no BISE). University degrees and transcripts (Bachelor's/Master's) require **HEC e-Services → MOFA**. | IBCC, HEC, MOFA Pakistan |
| **BR-005** | **MOFA Prerequisite (`HARD_BLOCKING`)** | MOFA Apostille / FALO attestation cannot proceed until the underlying educational document has received prior IBCC (for school/college) or HEC (for university) attestation. | MOFA Apostille Checklist |
| **BR-006** | **Conditional Police Certificate** | Police Character Certificates shall not be presented as a universal default requirement for all German student visas; they are triggered conditionally only when requested by the Consular Services Portal, mission, or specific university/scholarship. | Consular Services Portal (`digital.diplo.de/studium`) |
| **BR-007** | **Scholarship Visa Proof Rule** | Only scholarships awarded by **HEC Pakistan** or recognized German public/DAAD bodies qualify as official financial proof for a German student visa. Scholarships awarded solely by a Pakistani university are insufficient. | German Missions Pakistan |
| **BR-008** | **Mandatory Portal Uploads** | On the Consular Services Portal (`digital.diplo.de/studium`), previous degree certificates and transcripts must be uploaded even if a portal field appears optional. | German Missions Pakistan Study Visa Guide |
| **BR-009** | **Remonstration Abolition** | Formal visa remonstration (administrative appeal against refusal) was abolished effective **1 July 2025**. NAVIGO must never advise students to file a remonstration for refusals after this date. | `pakistan.diplo.de/pk-en/service/2208622-2208622` |
| **BR-010** | **Legalisation Suspension (*Amtshilfe*)** | Formal diplomatic legalisation of Pakistani public documents by German Missions remains suspended; verification occurs via *Amtshilfe* (official administrative assistance) when requested. | `pakistan.diplo.de/pk-en/service/legal-uess-1680522` |
| **BR-011** | **Versioned Regulatory Values** | All statutory fees and thresholds (e.g., *Sperrkonto* `€992/month` / `€11,904/year` effective 1 Jan 2025, visa fee `€75`, HEC `Rs. 3,000/doc`, IBCC `PKR 1,200/doc`) must be stored as versioned records with `effective_from`, `source_url`, and `verification_status`—never hardcoded in UI or business logic. | Engineering Policy |
| **BR-012** | **Blocked Account Neutrality** | NAVIGO shall present recognized *Sperrkonto* providers neutrally without commercial ranking, affiliate bias, or paid promotion. | Product Philosophy |
| **BR-013** | **Bavarian Formula Bounds** | German grade conversion via the Modified Bavarian Formula must clamp results to `[1.0, 4.0]` and classify: `1.0–1.5` (*Sehr gut*), `1.6–2.5` (*Gut*), `2.6–3.5` (*Befriedigend*), `3.6–4.0` (*Ausreichend*). | KMK / Bavarian Formula |
| **BR-014** | **Retrieval vs. Verification Separation** | Automated scraping retrieves external content but does not automatically mark it `Verified`. Records retain `Verification Required` or `Unverified` status until validated against schema rules or reviewed by an Admin. | Data Governance |
| **BR-015** | **Self-Service Boundary** | NAVIGO shall never offer human lawyer consultations, paid application filing, or automated embassy appointment booking/queue-bypassing. | Product Scope |
| **BR-016** | **Privacy & Zero PII to External AI** | Student vault files, passport numbers, CNICs, and personal PII shall never be indexed into the shared RAG Vector DB or sent to external LLM/embedding APIs. | Security & Privacy |

---

## 4. Functional Requirements (11 Product Modules)

Requirements follow atomic IDs (`FR-<MODULE>-<NNN>`). Priorities: **P1 (Must Have)**, **P2 (Should Have)**, **P3 (Nice to Have)**.

### 4.1 Module 1: Authentication & User Profile (`AUTH`)

- **FR-AUTH-001 — User Registration & Password Security (P1 | Release 1)**
  - **Description:** Students shall register using a unique email address and a password meeting complexity rules (≥8 characters, mixed case, digit). Passwords shall be hashed using `Argon2id`.
  - **Preconditions:** User is unauthenticated.
  - **Inputs:** `email`, `password`, `full_name`.
  - **Processing:** Validate email format and uniqueness; hash password with Argon2id; create `USERS` record with `role = STUDENT` and `is_verified = false`.
  - **Outputs:** Account created; 6-digit OTP dispatched to `email`.
  - **Exceptions:** Duplicate email → `HTTP 409`; weak password → `HTTP 422`.
  - **Acceptance Criteria:** Account is persisted with Argon2id hash; plaintext password is never stored or logged.
  - **Traceability:** `UC-01` | `BR-016` | `USERS`.

- **FR-AUTH-002 — Email OTP Verification & Password Reset (P1 | Release 1)**
  - **Description:** Users shall verify their email via a 6-digit OTP (10-minute TTL, max 3 requests/hour per email) and reset forgotten passwords without reusing the last 3 passwords.
  - **Preconditions:** Registered user account exists.
  - **Inputs:** `email`, `otp_code` (or `new_password` for reset).
  - **Processing:** Verify OTP hash and expiry; mark `is_verified = true`; for reset, check password history of last 3 hashes.
  - **Outputs:** Verification confirmation or reset success.
  - **Exceptions:** Expired/invalid OTP → `HTTP 400`; rate limit exceeded → `HTTP 429`.
  - **Acceptance Criteria:** Expired OTPs (>10 min) are rejected; >3 OTP requests/hour are blocked; password reset rejects reuse of any of the user's last 3 password hashes (`HTTP 422`).
  - **Traceability:** `UC-01` | `USERS`, `AUTH_TOKENS`.

- **FR-AUTH-003 — Session Management & Brute-Force Protection (P1 | Release 1)**
  - **Description:** Authenticated sessions shall use HTTP-only, `Secure`, `SameSite=Lax` JWT cookies. After 5 consecutive failed logins, the account shall enforce a 15-minute cooldown.
  - **Preconditions:** Verified user account.
  - **Inputs:** `email`, `password`.
  - **Processing:** Verify Argon2id hash; track `failed_login_count`; lock login for 15 minutes at count 5.
  - **Outputs:** Session cookie issued (`HTTP 200`).
  - **Exceptions:** Invalid credentials → `HTTP 401`; locked account → `HTTP 429/403`.
  - **Acceptance Criteria:** 6th login attempt within 15 minutes of 5 failures returns `HTTP 429/403` even with correct password.
  - **Traceability:** `UC-01` | `USERS`.

- **FR-AUTH-004 — Student Onboarding & Jurisdiction Assignment (P1 | Release 1)**
  - **Description:** Collects student province/city (`ICT`, `Punjab`, `KP`, `AJK`, `Gilgit-Baltistan`, `Sindh`, `Balochistan`), current qualification (`HSSC`, `A-Levels`, `BS 4-Year`, `Master`), target degree (`Bachelor` / `Master`), grading scale (`pk_pct`, `pk_cgpa`), and target intake (`Winter` / `Summer`), and automatically assigns the competent German Mission.
  - **Preconditions:** Authenticated student (`UC-01`).
  - **Inputs:** Onboarding profile JSON.
  - **Processing:** Apply `BR-002` and `BR-003` to map province/city to Islamabad Embassy or Karachi Consulate General (plus Lahore/Quetta Honorary Consul advisory); persist `USER_PROFILES`; trigger initial journey generation (`FR-JRN-001`).
  - **Outputs:** Saved profile + assigned `mission_id` + initialized journey.
  - **Exceptions:** Missing required field → `HTTP 422`.
  - **Acceptance Criteria:** Selecting `Punjab` maps to `DE-PAK-ISLAMABAD-EMB`; selecting `Sindh` maps to `DE-PAK-KARACHI-CG`.
  - **Traceability:** `UC-01` | `BR-002`, `BR-003` | `USER_PROFILES`, `MISSIONS_PK`.

- **FR-AUTH-005 — Role-Based Access Control (RBAC) Enforcement (P1 | Release 1)**
  - **Description:** Enforces role-based authorization separating `STUDENT` and `ADMIN` privileges across all API endpoints.
  - **Preconditions:** Authenticated session JWT.
  - **Inputs:** API request with user role claim.
  - **Processing:** Middleware checks route role policy; deny `STUDENT` access to `/api/v1/admin/*`.
  - **Outputs:** Authorized response or denial.
  - **Exceptions:** Unauthenticated → `HTTP 401`; unauthorized role → `HTTP 403 Forbidden`.
  - **Acceptance Criteria:** Calling any `/api/v1/admin/*` endpoint with a `STUDENT` session returns `HTTP 403`.
  - **Traceability:** `UC-11`, `UC-12` | `USERS`.

- **FR-AUTH-006 — Self-Service Data Export & Account Deletion (P1 | Release 1)**
  - **Description:** Enables students to export their profile, journey checklist, and document metadata as JSON (`GET /api/v1/profile/export`) and permanently delete their account and all associated vault files (`DELETE /api/v1/profile`).
  - **Preconditions:** Authenticated student (`STUDENT` role).
  - **Inputs:** Export request or confirmed deletion request (with password re-entry).
  - **Processing:** For export, serialize `USER_PROFILES`, `USER_JOURNEYS`, `CHECKLIST_ITEMS`, `USER_SHORTLISTS`, and `USER_DOCUMENTS` metadata; for deletion, purge S3 vault objects and cascade-delete user database records.
  - **Outputs:** Downloadable JSON archive or permanent deletion confirmation (`HTTP 200`).
  - **Acceptance Criteria:** Deleting a test account removes all user DB rows and returns `404` for previously uploaded S3 object keys.
  - **Traceability:** `UC-01`, `UC-08` | `BR-016` | `USERS`, `USER_PROFILES`, `USER_DOCUMENTS`.

### 4.2 Module 2: University Discovery (`UNI`)

- **FR-UNI-001 — Ranked University Catalogue (P1 | Release 1)**
  - **Description:** Displays curated German universities selected via official German institutional benchmarks (DFG *Förderatlas*, Excellence Strategy, TU9, U15, UAS7) with transparent selection methodology. Target baseline: 50 universities.
  - **Preconditions:** University data loaded in PostgreSQL.
  - **Inputs:** Optional filters (`federal_state`, `institution_type`, `tuition_free_eu`, `application_route`, `search_query`).
  - **Processing:** Query `UNIVERSITIES` table; display city, federal state, institution type, EU/non-EU tuition status (flagging Baden-Württemberg `€1,500/sem` and TUM non-EU fees vs. `€0` tuition-free states), application route (*uni-assist* / direct portal), English/German programme counts, `official_url`, and `last_verified_at`.
  - **Outputs:** Paginated list of university records.
  - **Exceptions:** Empty filter match → return empty list with clear reset prompt.
  - **Acceptance Criteria:** Each university card displays `official_url`, `non_eu_tuition_eur`, and `last_verified_at`.
  - **Traceability:** `UC-02` | `BR-014` | `UNIVERSITIES`.

- **FR-UNI-002 — University & Programme Shortlisting and Comparison (P2 | Release 1)**
  - **Description:** Allows students to save/remove universities and programmes to a personal shortlist (`USER_SHORTLISTS`) linked to their journey, and compare up to 4 shortlisted items side-by-side (tuition, language, deadlines, application route).
  - **Preconditions:** Authenticated student.
  - **Inputs:** `university_id` / `course_id`, action (`add` / `remove` / `compare`).
  - **Processing:** Persist shortlist entry in `USER_SHORTLISTS` under `user_id`; render side-by-side comparison matrix for selected items.
  - **Outputs:** Updated shortlist state or comparison table.
  - **Acceptance Criteria:** Shortlisted universities/programmes persist across sessions, appear in Journey Milestone 2, and render in side-by-side comparison.
  - **Traceability:** `UC-02` | `UNIVERSITIES`, `COURSES`, `USER_SHORTLISTS`.

### 4.3 Module 3: Programme & Admission Discovery (`PROG`)

- **FR-PROG-001 — Multi-Discipline Programme Search & Filtering (P1 | Release 1)**
  - **Description:** Enables searching and filtering across NAVIGO's curated Bachelor's and Master's programme catalogue sourced from DAAD International Programmes (initial baseline snapshot: 2,141 courses across 237 disciplines as of Nov 2026).
  - **Preconditions:** `COURSES` table populated.
  - **Inputs:** `degree_level` (`Bachelor` / `Master`), `teaching_language` (`English` / `German` / `Bilingual`), `field_of_study`, `university_id`, `intake_semesters` (`Winter` / `Summer`), keyword query.
  - **Processing:** Execute parameterized SQL filtering with pagination (`limit`, `offset`).
  - **Outputs:** Matching programme list with title, university, degree, language, discipline, and tuition note.
  - **Acceptance Criteria:** Filtering `degree_level=Master` and `teaching_language=English` returns only matching Master's programmes in < 300ms.
  - **Traceability:** `UC-02` | `COURSES`.

- **FR-PROG-002 — Programme Detail, Eligibility & Deadline View (P1 | Release 1)**
  - **Description:** Displays programme eligibility notes (language CEFR requirements, academic background), application deadlines, application route (*uni-assist* VPD vs. direct university portal), and clickable `official_url`.
  - **Preconditions:** Valid `course_id`.
  - **Inputs:** `course_id`.
  - **Processing:** Join `COURSES` with `UNIVERSITIES` and `ADMISSION_REQS`.
  - **Outputs:** Detailed programme view with `source_url` and `last_verified_at`.
  - **Acceptance Criteria:** Every programme detail view includes a working external `official_url` and `last_verified_at` timestamp.
  - **Traceability:** `UC-02` | `COURSES`, `ADMISSION_REQS`.

### 4.4 Module 4: Scholarship Discovery (`SCHOL`)

- **FR-SCHOL-001 — Dual-Country Scholarship Directory (P1 | Release 1)**
  - **Description:** Lists German scholarships (DAAD EPOS, STEM, Master's, *Deutschlandstipendium*, German foundations) and Pakistani scholarships (HEC Overseas, HEC-DAAD joint calls) with degree eligibility, stipend amounts, health insurance coverage, and official portal links.
  - **Preconditions:** `SCHOLARSHIPS` table populated.
  - **Inputs:** Filters (`country_source`, `eligible_degrees`, `reduces_blocked_account`, `status`).
  - **Processing:** Query `SCHOLARSHIPS` and `SCHOLARSHIP_ELIG`.
  - **Outputs:** Filtered scholarship cards with `official_url` and `last_verified_at`.
  - **Acceptance Criteria:** Users can filter specifically for Master's scholarships that reduce blocked-account requirements.
  - **Traceability:** `UC-03` | `SCHOLARSHIPS`, `SCHOLARSHIP_ELIG`.

- **FR-SCHOL-002 — Visa Financial-Proof Compliance Flagging (P1 | Release 1)**
  - **Description:** Explicitly flags whether each scholarship qualifies as official financial proof for a German student visa, enforcing `BR-007` (HEC-awarded scholarships qualify; Pakistani university-awarded scholarships do not).
  - **Preconditions:** Scholarship record displayed.
  - **Inputs:** `reduces_blocked_account` boolean and `country_source`.
  - **Processing:** Render clear visual badge (`Accepted for Visa Financial Proof` vs. `Not Sufficient Alone for Visa Proof — Sperrkonto Required`).
  - **Outputs:** Compliance badge + explanatory tooltip citing `pakistan.diplo.de`.
  - **Acceptance Criteria:** Any Pakistani university-internal scholarship displays a clear warning that it cannot replace a *Sperrkonto*.
  - **Traceability:** `UC-03` | `BR-007` | `SCHOLARSHIPS`.

### 4.5 Module 5: Document & Authority Intelligence (`DOC`)

- **FR-DOC-001 — Pakistani Authority Guide Directory (P1 | Release 1)**
  - **Description:** Provides structured guides for **BISE**, **IBCC**, **HEC e-Services**, **MOFA Apostille/FALO**, and **NADRA** (`CNIC`, `NICOP`, `FRC`), including official portal URLs, versioned fees, required originals/copies, and verification status.
  - **Preconditions:** `PK_AUTHORITIES` and `DOC_PROCEDURES` populated.
  - **Inputs:** Authority category or student qualification filter.
  - **Processing:** Retrieve authority procedures and linked `REGULATORY_VALUES`.
  - **Outputs:** Step-by-step authority guide with `source_url` and `last_verified_at`.
  - **Acceptance Criteria:** HEC and IBCC guides dynamically render active fee values, `effective_from` dates, and `verification_status` from `REGULATORY_VALUES` (`BR-011`).
  - **Traceability:** `UC-06` | `BR-004`, `BR-011` | `PK_AUTHORITIES`, `DOC_PROCEDURES`, `REGULATORY_VALUES`.

- **FR-DOC-002 — Conditional Procedure Workflow Engine (P1 | Release 1)**
  - **Description:** Dynamically computes the applicable document attestation sequence based on student qualification (`HSSC` vs. `O/A-Levels` vs. `BS 4-Year`/`Master`), document language, and conditional triggers (e.g., *Studienkolleg* check, Certified Copies / Sworn Translation, and Police Character Certificate only when requested).
  - **Preconditions:** Student profile qualification set (`FR-AUTH-004`).
  - **Inputs:** `qualification`, `target_degree`, optional flags (`pcc_requested`, `non_english_german_doc`).
  - **Processing:** Traverse `DOC_PROCEDURES` and `PROCEDURE_DEPS` DAG; enforce `BR-004` (`HSSC: BISE → IBCC → MOFA`, `O/A-Levels: Cambridge/Edexcel → IBCC Equivalence → MOFA`, `BS/Master: HEC → MOFA`), `BR-005` (`HARD_BLOCKING` before MOFA), and `BR-006` (conditional Police Certificate).
  - **Outputs:** Ordered, conditional procedure tree showing mandatory vs. conditional steps (including *Studienkolleg* advisory for HSSC and Certified Copies / Sworn Translation per `REF-06`).
  - **Acceptance Criteria:** `HSSC` applicant receives `BISE → IBCC → MOFA` (+ *Studienkolleg* advisory); `A-Levels` applicant receives `IBCC Equivalence → MOFA` (without BISE); `BS 4-Year` applicant receives `HEC → MOFA`; Police Certificate appears as conditional (`Not Required by Default`).
  - **Traceability:** `UC-06` | `BR-001`, `BR-004`, `BR-005`, `BR-006` | `DOC_PROCEDURES`, `PROCEDURE_DEPS`.

![Figure 6 — Conditional Document Procedure Activity Diagram](diagrams_v2/fig6_document_procedure_activity.png)

### 4.6 Module 6: Embassy & Visa Rules Engine (`VISA`)

- **FR-VISA-001 — Jurisdiction-Aware German Mission Directory (P1 | Release 1)**
  - **Description:** Displays verified contact details, addresses, opening hours, appointment channels, and service boundaries for **German Embassy Islamabad**, **German Consulate General Karachi**, **Honorary Consul Lahore**, and **Honorary Consul Quetta**.
  - **Preconditions:** `MISSIONS_PK` populated.
  - **Inputs:** Optional `province` or `mission_id`.
  - **Processing:** Enforce `BR-002` and `BR-003`; highlight Quetta `Verification Required` status and Lahore Lahore/Sargodha-only scope.
  - **Outputs:** Mission cards with explicit service capability badges (`student_visa_supported`, `blocked_account_attestation`, `certified_study_copies`).
  - **Acceptance Criteria:** Lahore Honorary Consul card explicitly states *No Visas / No Passports / No German Translation Attestation*.
  - **Traceability:** `UC-10` | `BR-002`, `BR-003` | `MISSIONS_PK`.

- **FR-VISA-002 — Student Visa & Consular Rules Engine (P1 | Release 1)**
  - **Description:** Presents the Consular Services Portal (`digital.diplo.de/studium`) process, mandatory document upload rule (`BR-008`), versioned `€75` Category D fee, `€25` signature attestation fee, **1 July 2025 remonstration abolition** (`BR-009`), and suspended legalisation / *Amtshilfe* rule (`BR-010`).
  - **Preconditions:** `VISA_RULES` and `REGULATORY_VALUES` populated.
  - **Inputs:** `jurisdiction` (`Islamabad` / `Karachi`).
  - **Processing:** Filter rules by jurisdiction and attach `effective_from` and `verification_status`.
  - **Outputs:** Structured visa rules checklist and timeline notes.
  - **Acceptance Criteria:** Remonstration abolition effective `2025-07-01` and mandatory transcript/degree upload rule are prominently displayed.
  - **Traceability:** `UC-10` | `BR-001`, `BR-008`, `BR-009`, `BR-010`, `BR-011` | `VISA_RULES`.

### 4.7 Module 7: Financial Planning & Self-Service Calculators (`FIN`)

- **FR-FIN-001 — Modified Bavarian Grade Calculator (P1 | Release 1)**
  - **Description:** Converts Pakistani Percentage (`max=100, minPass=50`), Pakistani CGPA (`max=4.0, minPass=2.0`), or custom grading scales to the German 1.0–4.0 scale using:
    $$N_{\text{German}} = 1 + 3 \times \frac{N_{\max} - N_d}{N_{\max} - N_{\min}}$$
  - **Preconditions:** None (public or authenticated tool).
  - **Inputs:** `obtained_grade` ($N_d$), `max_grade` ($N_{\max}$), `min_passing_grade` ($N_{\min}$).
  - **Processing:** Validate $N_{\min} \le N_d \le N_{\max}$ and $N_{\max} > N_{\min}$; compute formula; clamp to `[1.0, 4.0]`; assign German grade band (`BR-013`).
  - **Outputs:** Exact & rounded German grade + classification (*Sehr gut*, *Gut*, *Befriedigend*, *Ausreichend*).
  - **Exceptions:** Invalid bounds ($N_d < N_{\min}$ or $N_d > N_{\max}$) → `HTTP 422` validation error.
  - **Acceptance Criteria:** `82% (max=100, min=50)` outputs `2.08` (`2.1 Gut`); `3.5 CGPA (max=4.0, min=2.0)` outputs `1.75` (`1.8 Gut`).
  - **Traceability:** `UC-04` | `BR-013`.

- **FR-FIN-002 — Blocked Account (*Sperrkonto*) Financial Calculator (P1 | Release 1)**
  - **Description:** Computes required *Sperrkonto* deposit using the active versioned monthly statutory rate (`€992/month` / `€11,904/year` effective 1 Jan 2025) minus any eligible HEC/DAAD scholarship stipend.
  - **Preconditions:** `REGULATORY_VALUES` contains active `sperrkonto_monthly_eur`.
  - **Inputs:** `duration_months` (1–12, default 12), `monthly_scholarship_eur` (default 0), `scholarship_qualifies_for_visa` (boolean).
  - **Processing:** If `scholarship_qualifies_for_visa == true`, compute `max(0, (months * rate) - (scholarship * months))`; otherwise ignore university scholarship (`BR-007`). Display recognized providers neutrally (`BR-012`) and note `€25` signature attestation fee if applicable.
  - **Outputs:** Total required EUR, effective rate date, and neutrality disclaimer.
  - **Acceptance Criteria:** 12 months with `0` scholarship outputs `€11,904`; non-qualifying Pakistani university scholarship does not reduce required *Sperrkonto* balance.
  - **Traceability:** `UC-05` | `BR-007`, `BR-011`, `BR-012` | `REGULATORY_VALUES`.

### 4.8 Module 8: Personalized Student Journey (`JRN`)

- **FR-JRN-001 — Conditional 4-Milestone Journey Generator (P1 | Release 1)**
  - **Description:** Generates a personalized 4-milestone roadmap upon onboarding:
    1. *Milestone 1: Identity & Academic Attestation*
    2. *Milestone 2: University Applications & Admission*
    3. *Milestone 3: Financial Proof & Consular Visa*
    4. *Milestone 4: Arrival & Residence Legalization* (*Anmeldung* 14 days → *Aufenthaltstitel* § 16b)
  - **Preconditions:** Onboarding profile saved (`FR-AUTH-004`).
  - **Inputs:** `user_id`, `qualification`, `target_degree`, `province`.
  - **Processing:** Instantiate `USER_JOURNEYS` and conditional `CHECKLIST_ITEMS` using `BR-002`, `BR-004`, `BR-005`, `BR-006`.
  - **Outputs:** Personalized checklist grouped by 4 milestones with overall completion percentage.
  - **Acceptance Criteria:** A Master's student from Lahore receives HEC → MOFA items and Islamabad Embassy visa items; no APS items appear.
  - **Traceability:** `UC-07` | `BR-001`..`BR-006` | `USER_JOURNEYS`, `CHECKLIST_ITEMS`.

- **FR-JRN-002 — Dependency-Enforced Checklist State Transitions (P1 | Release 1)**
  - **Description:** Enforces `HARD_BLOCKING` prerequisites between checklist items so dependent steps (e.g., MOFA Apostille) cannot be marked `COMPLETED` before prerequisites (IBCC or HEC attestation).
  - **Preconditions:** Active `USER_JOURNEYS`.
  - **Inputs:** `item_id`, `target_status` (`PENDING`, `IN_PROGRESS`, `COMPLETED`, `SKIPPED_NOT_APPLICABLE`).
  - **Processing:** Check prerequisite `CHECKLIST_ITEMS` for `HARD_BLOCKING` edges; block invalid completion with clear explanation; recalculate progress percentage.
  - **Outputs:** Updated checklist item and progress percentage.
  - **Exceptions:** Unmet `HARD_BLOCKING` prerequisite → `HTTP 409 Conflict` listing blocking items.
  - **Acceptance Criteria:** Attempting to complete `MOFA Apostille` while `HEC Attestation` is `PENDING` returns `HTTP 409`.
  - **Traceability:** `UC-07` | `BR-005` | `CHECKLIST_ITEMS`.

![Figure 7 — Personalized 4-Milestone Journey Activity Diagram](diagrams_v2/fig7_journey_activity.png)

### 4.9 Module 9: Student Document Vault (`VLT`)

- **FR-VLT-001 — Encrypted Document Upload & Standardized Naming (P1 | Release 1)**
  - **Description:** Allows students to upload PDF, PNG, or JPEG scans (≤10 MB), validates MIME magic bytes, computes SHA-256 integrity hashes, renames files to `LastName_FirstName_<Category>_<seq>.<ext>` (preventing multi-file collisions within the same category), and stores them in AES-256 encrypted S3 object storage.
  - **Preconditions:** Authenticated student.
  - **Inputs:** Multipart file, `doc_category` (`PASSPORT`, `CNIC`, `FRC`, `HSSC`, `DEGREE`, `TRANSCRIPT`, `SPERRKONTO`, `ADMISSION_LETTER`, `OTHER`).
  - **Processing:** Validate file size ≤10 MB and allowed MIME type; compute SHA-256; upload to S3 with SSE-AES256; insert `USER_DOCUMENTS` row with `status = UPLOADED`.
  - **Outputs:** Document metadata record (never raw S3 credentials).
  - **Exceptions:** Oversized (>10 MB) or invalid file type → `HTTP 422`.
  - **Acceptance Criteria:** Uploaded file is encrypted at rest, accessible only via short-lived presigned URL to the owning user (`RLS`), and never sent to external AI APIs (`BR-016`).
  - **Traceability:** `UC-08` | `BR-016` | `USER_DOCUMENTS`.

- **FR-VLT-002 — User-Managed Document Readiness Tracking (P1 | Release 1)**
  - **Description:** Tracks student-managed readiness states (`NOT_UPLOADED`, `UPLOADED`, `READY_FOR_PORTAL`, `EXPIRED`) and allows secure download or permanent deletion.
  - **Preconditions:** `USER_DOCUMENTS` record owned by authenticated user.
  - **Inputs:** `doc_id`, `status` or delete request.
  - **Processing:** Verify ownership via RLS; update state or delete both S3 object and DB metadata.
  - **Outputs:** Updated status or deletion confirmation.
  - **Acceptance Criteria:** Deleting a document removes both the database row and the S3 object.
  - **Traceability:** `UC-08` | `USER_DOCUMENTS`.

### 4.10 Module 10: Citation-Grounded AI Assistant (`AI`) — **Release 2**

- **FR-AI-001 — Semantic Retrieval & Evidence-Grounded Synthesis (P1 | Release 2)**
  - **Description:** Accepts natural-language student questions, retrieves top-$k$ relevant chunks from the RAG Vector DB (optionally filtered by domain: `universities`, `courses`, `scholarships`, `visa_rules`, `pakistan_docs`, `missions_pakistan`), and generates answers strictly from retrieved chunks.
  - **Preconditions:** Release 2 Vector DB populated from verified/staged corpus.
  - **Inputs:** `query_text`, optional `domain_filter`.
  - **Processing:** Strip any detected PII (`BR-016`); embed query; retrieve top-$k$ chunks; prompt LLM with strict instruction to answer solely from provided context.
  - **Outputs:** Structured answer + list of source citations (`title`, `source_url`, `last_verified_at`).
  - **Acceptance Criteria:** 100% of factual claims in evaluated test queries map to retrieved chunks; zero APS Pakistan hallucinations (`BR-001`).
  - **Traceability:** `UC-09` | `BR-001`, `BR-014`, `BR-016` | `RAG_CHUNKS`.

- **FR-AI-002 — Uncertainty Disclosure & Verification Warnings (P1 | Release 2)**
  - **Description:** If retrieved chunks carry `verification_status = Verification Required` or no relevant chunks meet the similarity threshold, the assistant must explicitly state the uncertainty and direct the user to the official portal rather than guessing.
  - **Preconditions:** Query executed (`FR-AI-001`).
  - **Inputs:** Retrieved chunk metadata and similarity scores.
  - **Processing:** Check `verification_status` and minimum similarity threshold; inject mandatory warning banner when triggered.
  - **Outputs:** Response with explicit `Verification Required` disclosure and official link.
  - **Acceptance Criteria:** Querying Quetta Honorary Consul fees returns the `Verification Required` warning and directs the student to Karachi Consulate General.
  - **Traceability:** `UC-09` | `BR-003`, `BR-014` | `RAG_CHUNKS`.

### 4.11 Module 11: Data Management, Staging & Verification (`DM`)

- **FR-DM-001 — Curated Baseline & Versioned Regulatory Registry (P1 | Release 1)**
  - **Description:** Provides an Admin interface and structured YAML/DB loader to manage curated baseline datasets (`top_50_universities.yaml`, `curated_pakistan_missions_and_docs.yaml`) and versioned `REGULATORY_VALUES` (`effective_from`, `effective_to`, `source_url`, `verification_status`).
  - **Preconditions:** Authenticated `ADMIN` user.
  - **Inputs:** Updated regulatory value or curated baseline entry.
  - **Processing:** Validate schema; record previous value as `Historical` and insert new active version; write to `AUDIT_LOG`.
  - **Outputs:** Updated active regulatory record.
  - **Acceptance Criteria:** Updating the *Sperrkonto* monthly rate preserves the historical `€992` record with `effective_to` date and logs the admin action.
  - **Traceability:** `UC-12` | `BR-011`, `BR-014` | `REGULATORY_VALUES`, `AUDIT_LOG`.

- **FR-DM-002 — Automated Scraper Pipeline & Excel Staging (P2 | Release 1 Manual / Release 2 Scheduled)**
  - **Description:** Executes the 4-bot collection pipeline (`university_bot`, `scholarship_bot`, `visa_rules_bot`, `pakistan_docs_bot`) respecting `robots.txt` and per-host rate limits (`≥ 1.5s`), exporting normalized sheets to `data/excel/navigo_master_data.xlsx`.
  - **Preconditions:** Configured `config/sources.yaml`.
  - **Inputs:** Bot selection (`all` or specific bot).
  - **Processing:** Fetch official endpoints/pages; normalize into typed records; export multi-sheet Excel workbook.
  - **Outputs:** `navigo_master_data.xlsx` + execution error report.
  - **Acceptance Criteria:** Pipeline completes with 0 unhandled exceptions and produces valid Excel sheets (`Universities`, `Courses`, `Scholarships`, `Visa_Rules`, `Pakistan_Documents`, `Missions_Pakistan`, `Change_Log`).
  - **Traceability:** `UC-11` | `BR-014` | `DOCUMENT_STATE`, `CHANGE_LOG`.

- **FR-DM-003 — SHA-256 Change Detection & Incremental Vector Sync (P2 | Release 2)**
  - **Description:** `ChangeTracker` compares normalized SHA-256 content hashes against `DOCUMENT_STATE`, logs `added`, `modified`, or `removed` events to `CHANGE_LOG`, and triggers incremental `RAG_CHUNKS` updates without full re-indexing.
  - **Preconditions:** Previous `DOCUMENT_STATE` hashes exist.
  - **Inputs:** Newly scraped normalized documents.
  - **Processing:** Compute SHA-256; diff against stored hash; delete stale chunks and re-embed only changed documents.
  - **Outputs:** Updated `CHANGE_LOG` and synchronized `RAG_CHUNKS`.
  - **Acceptance Criteria:** Modifying 1 visa rule re-embeds only that rule's chunks while leaving unchanged university chunks untouched.
  - **Traceability:** `UC-11` | `DOCUMENT_STATE`, `CHANGE_LOG`, `RAG_CHUNKS`.

---

## 5. Non-Functional Requirements

Every NFR specifies a realistic target for a four-member student team alongside explicit measurement conditions. Targets marked **[Proposed Target — Team Approval Required]** have not yet been load-tested and must be validated during QA.

| NFR ID | Category | Requirement & Target | Measurement Condition & Release |
| :--- | :--- | :--- | :--- |
| **NFR-PERF-001** | **Web Page Load** | First Contentful Paint (FCP) ≤ 2.0 s on standard broadband; ≤ 3.0 s on simulated 4G mobile. **[Proposed Target]** | Measured via Lighthouse on production build (Release 1). |
| **NFR-PERF-002** | **REST API Latency** | Core deterministic endpoints (`/universities`, `/courses`, `/tools/*`, `/journey`) `p95` response time ≤ 350 ms. **[Proposed Target]** | Measured via Locust/k6 under 50 concurrent virtual users (Release 1). |
| **NFR-PERF-003** | **Concurrency (MVP)** | Support ≥ 50 concurrent active student sessions in Release 1; scale to ≥ 250 concurrent sessions in Release 2. **[Proposed Target]** | Single-instance FastAPI + PostgreSQL connection pool benchmark (Release 1 / Release 2). |
| **NFR-PERF-004** | **RAG Query Latency** | End-to-end RAG query response (`POST /api/v1/rag/query`) ≤ 4.0 s `p95` (excluding upstream LLM outage). **[Proposed Target]** | Measured across 50 representative queries in Release 2. |
| **NFR-SEC-001** | **Transport & Storage Encryption** | TLS 1.2/1.3 enforced for all HTTP traffic; S3 Document Vault objects encrypted at rest via AES-256; passwords hashed with Argon2id. | Verified via TLS scan, S3 bucket policy audit, and DB inspection (Release 1). |
| **NFR-SEC-002** | **Tenant Isolation (RLS)** | PostgreSQL Row-Level Security (RLS) enforces strict per-user isolation on `USER_PROFILES`, `USER_JOURNEYS`, `CHECKLIST_ITEMS`, and `USER_DOCUMENTS`. | Verified via automated cross-tenant integration tests (Release 1). |
| **NFR-SEC-003** | **Input Validation & OWASP** | All database queries use SQLAlchemy parameterized bindings; file uploads validate magic bytes and ≤ 10 MB size; rate limiting enforced on auth endpoints (5 req/min). | Verified via automated `pytest` security suite and OWASP ZAP baseline scan (Release 1). |
| **NFR-SEC-004** | **Privacy & Data Deletion** | Students can export their profile/checklist JSON and permanently delete their account and all vault files (GDPR-aligned self-service). | Verified via end-to-end account deletion test checking DB + S3 removal (Release 1). |
| **NFR-USE-001** | **Responsiveness & Accessibility** | Responsive UI across Mobile (`<640px`), Tablet (`640–1024px`), and Desktop (`>1024px`); keyboard navigation and WCAG 2.1 Level A/AA contrast compliance. | Verified via Chrome DevTools responsive audit and axe-core (Release 1). |
| **NFR-USE-002** | **Mandatory Legal Transparency** | Persistent informational disclaimer (*"NAVIGO is an independent self-service informational tool, not an official government or embassy portal"*) visible on all primary views. | Verified via UI inspection across all routes (Release 1). |
| **NFR-REL-001** | **Availability & Backups** | Target 99.0% monthly uptime during academic semester **[Proposed Target]**; daily automated PostgreSQL backups with 14-day retention. | Verified via backup restore drill prior to Release 1 launch. |
| **NFR-MAINT-001** | **Code Quality & Test Coverage** | ≥ 75% backend unit/integration test coverage (`pytest`), OpenAPI 3.0 schema auto-generated by FastAPI, and versioned Alembic migrations. | Verified in CI pipeline on every pull request (Release 1). |

---

## 6. External Interface Requirements

### 6.1 User Interfaces (`IR-UI-001`)
NAVIGO provides six primary student-facing views plus one Admin Data Audit view:
1. **Student Dashboard:** Mission assignment badge, 4-milestone progress bar, next unblocked checklist actions, and disclaimer banner.
2. **Universities & Programmes Explorer:** Multi-facet search across Top 50 universities and 2,141+ courses.
3. **Scholarship Directory:** German/Pakistani scholarships with visa financial-proof compliance badges.
4. **Documents, Authorities & Missions:** Conditional procedure tree (BISE/IBCC/HEC/MOFA/NADRA) and jurisdiction-aware German Mission cards.
5. **Calculators:** Modified Bavarian Grade Converter and *Sperrkonto* Financial Calculator.
6. **Journey & Document Vault:** Interactive 4-milestone checklist and encrypted file upload/readiness manager.
7. **AI Assistant (Release 2):** Citation-grounded Q&A panel with clickable `source_url` badges.
8. **Admin Data Audit Panel (`ADMIN` only):** Curated baseline editor, regulatory version manager, and scraper/Excel staging status viewer.

### 6.2 Software & Storage Interfaces (`IR-SW-001`)
- **Relational Database:** PostgreSQL 16+ accessed via SQLAlchemy 2.0 async/sync drivers and Alembic migrations.
- **Object Storage:** S3-compatible bucket (AWS S3 / Cloudflare R2 / MinIO for local dev) accessed via short-lived presigned URLs.
- **Vector Store (Release 2):** `pgvector` extension inside PostgreSQL (preferred for 4-member team operational simplicity) or Qdrant.

### 6.3 External Institutional Interfaces & Classification (`IR-EXT-001`)
NAVIGO explicitly distinguishes between documented APIs, public HTML portals, and curated fallbacks:

| External Source | Integration Type | Access Method & Constraint |
| :--- | :--- | :--- |
| **DAAD International Programmes** (`www2.daad.de/.../search.json`) | **Documented Public JSON Endpoint** | Polled weekly by `university_bot` with polite delay (`≥1.5s`). |
| **50 German University Portals** (`*.de`) | **Public HTML Websites (No Unified API)** | Monitored weekly; baseline metadata curated in `top_50_universities.yaml`. |
| **German Missions Pakistan** (`pakistan.diplo.de`) & **Consular Portal** (`digital.diplo.de`) | **Public HTML Websites (No Consular Queue API)** | Monitored daily by `visa_rules_bot`; never claims live appointment booking integration. |
| **HEC / IBCC / MOFA / NADRA** (`*.gov.pk`, `ibcc.edu.pk`) | **Public HTML Websites (Intermittent SSL/WAF Issues)** | Monitored daily where reachable (`ibcc.edu.pk`, `hec.gov.pk`); SSL-broken `.gov.pk` portals rely on curated baseline (`curated_pakistan_missions_and_docs.yaml`) + manual Admin verification. |

### 6.4 Communication Interfaces (`IR-COM-001`)
- Versioned RESTful JSON API over HTTPS (`/api/v1/...`).
- Rate limiting: `5 req/min` on authentication/OTP endpoints; `100 req/min` on standard read endpoints.

---

## 7. Data Requirements & Logical Data Model

### 7.1 Entity-Relationship Diagram (22 Core Entities)
![Figure 3 — NAVIGO Entity-Relationship Diagram (22 Core Entities)](diagrams_v2/fig3_er_diagram.png)

### 7.2 Logical Data Dictionary Summary

| Entity | Key Attributes | Purpose & Integrity Rules |
| :--- | :--- | :--- |
| `USERS` | `user_id (PK)`, `email (UNIQUE)`, `password_hash`, `role`, `is_verified`, `failed_login_count`, `locked_until` | Core authentication identity (`STUDENT` or `ADMIN`). |
| `USER_PROFILES` | `profile_id (PK)`, `user_id (FK)`, `province`, `city`, `qualification`, `target_degree`, `grading_scale`, `mission_id (FK)` | Stores academic profile and auto-assigned mission jurisdiction (`BR-002`). |
| `UNIVERSITIES` | `university_id (PK)`, `name`, `city`, `federal_state`, `institution_type`, `non_eu_tuition_eur`, `application_route`, `official_url`, `last_verified_at` | Ranked German university catalogue. |
| `COURSES` | `course_id (PK)`, `university_id (FK)`, `program_title`, `degree_level`, `teaching_language`, `field_of_study`, `intake_semesters`, `official_url` | Multi-discipline Bachelor's and Master's catalogue. |
| `ADMISSION_REQS` | `req_id (PK)`, `course_id (FK)`, `min_grade_german`, `language_cefr`, `uni_assist_required`, `notes` | Programme-specific entry prerequisites. |
| `SCHOLARSHIPS` | `scholarship_id (PK)`, `title`, `provider`, `country_source`, `monthly_stipend_eur`, `reduces_blocked_account`, `official_url` | German & Pakistani scholarships (`BR-007`). |
| `SCHOLARSHIP_ELIG` | `elig_id (PK)`, `scholarship_id (FK)`, `degree_level`, `nationality_scope`, `notes` | Eligibility constraints per scholarship. |
| `MISSIONS_PK` | `mission_id (PK)`, `office_name`, `office_type`, `city`, `jurisdiction`, `student_visa_supported`, `verification_status` | Islamabad, Karachi, Lahore, Quetta mission records (`BR-002`, `BR-003`). |
| `VISA_RULES` | `rule_id (PK)`, `mission_id (FK)`, `reg_id (FK)`, `topic`, `requirement_summary`, `effective_from`, `verification_status` | Versioned consular rules (`BR-008`..`BR-011`). |
| `PK_AUTHORITIES` | `authority_id (PK)`, `name`, `category`, `province_scope`, `online_portal_url`, `verification_status` | BISE, IBCC, HEC, MOFA, NADRA, Police authorities. |
| `DOC_PROCEDURES` | `proc_id (PK)`, `authority_id (FK)`, `reg_id (FK)`, `qualification_scope`, `steps_json`, `is_conditional`, `estimated_timeline` | Conditional document workflow steps (`BR-004`, `BR-006`). |
| `PROCEDURE_DEPS` | `dep_id (PK)`, `proc_id (FK)`, `prereq_proc_id (FK)`, `dependency_type` (`HARD_BLOCKING` / `SOFT`) | Acyclic dependency edges (`BR-005`). Must form a DAG. |
| `USER_JOURNEYS` | `journey_id (PK)`, `user_id (FK)`, `active_milestone`, `completion_pct`, `created_at` | Student's active 4-milestone relocation plan. |
| `CHECKLIST_ITEMS` | `item_id (PK)`, `journey_id (FK)`, `proc_id (FK)`, `milestone_no`, `status`, `is_blocked`, `updated_at` | Personalized checklist tasks with dependency enforcement. |
| `USER_DOCUMENTS` | `doc_id (PK)`, `user_id (FK)`, `doc_category`, `standardized_filename`, `sha256_hash`, `s3_key`, `readiness_status` | Encrypted personal document vault metadata (`BR-016`). |
| `REGULATORY_VALUES` | `reg_id (PK)`, `reg_key`, `numeric_value`, `currency`, `effective_from`, `effective_to`, `source_url`, `verification_status` | Versioned statutory fees & thresholds (`BR-011`). |
| `DOCUMENT_STATE` | `state_id (PK)`, `bot_name`, `domain`, `source_url`, `content_hash`, `verification_status`, `last_checked_at` | Scraper change-detection state. |
| `CHANGE_LOG` | `log_id (PK)`, `state_id (FK)`, `event_type` (`added`/`modified`/`removed`), `diff_summary`, `detected_at` | Audit trail of external source changes. |
| `RAG_CHUNKS` | `chunk_id (PK)`, `state_id (FK)`, `domain`, `chunk_text`, `embedding_vector`, `source_url`, `verification_status` | Release 2 vector index chunks. |
| `AUDIT_LOG` | `audit_id (PK)`, `user_id (FK)`, `action`, `target_entity`, `target_id`, `timestamp` | Security & administrative audit trail. |
| `USER_SHORTLISTS` | `shortlist_id (PK)`, `user_id (FK)`, `university_id (FK)`, `course_id (FK)`, `created_at` | Persists student university/programme shortlists for comparison (`FR-UNI-002`). |
| `AUTH_TOKENS` | `token_id (PK)`, `user_id (FK)`, `token_hash`, `token_type` (`OTP`/`PWD_HISTORY`), `expires_at` | Stores 10-min OTP hashes and last 3 password hashes (`FR-AUTH-002`). |

### 7.3 Data Ingestion & Verification Pipeline
![Figure 11 — Data Ingestion & Verification Pipeline](diagrams_v2/fig11_data_ingestion_pipeline.png)

---

## 8. Use Case Specifications

### 8.1 System Use Case Overview
![Figure 2 — NAVIGO Use Case Diagram](diagrams_v2/fig2_use_case.png)

### 8.2 Detailed Use Case Specifications (`UC-01` to `UC-12`)

| UC ID | Title & Actors | Preconditions | Main Flow | Alternative / Exception Flows | Postconditions |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **UC-01** | **Register & Onboard Profile** (`Student`) | Unauthenticated visitor. | 1. Register email/password (`Argon2id`). 2. Verify 6-digit OTP. 3. Submit province (`Punjab`), qualification (`BS 4-Year`), target (`Master`), intake (`Winter`). 4. System maps `Punjab → German Embassy Islamabad` (`BR-002`) and initializes 4-milestone journey. | *Alt:* Sindh/Balochistan maps to Karachi CG. *Exc:* >5 failed logins triggers 15-min lockout (`FR-AUTH-003`). | Verified user, `USER_PROFILES`, and `USER_JOURNEYS` created. |
| **UC-02** | **Search Universities & Programmes** (`Student`) | `UNIVERSITIES` and `COURSES` loaded. | 1. Open Explorer. 2. Filter `Degree=Master`, `Language=English`, `Field=Computer Science`. 3. Inspect programme details, non-EU tuition, and *uni-assist*/direct route. 4. Shortlist programme. | *Exc:* Zero matches shows "Reset Filters" prompt. | Shortlisted programmes saved to profile. |
| **UC-03** | **Discover Scholarships** (`Student`) | `SCHOLARSHIPS` loaded. | 1. Open Scholarship Directory. 2. Filter by `Master` and `reduces_blocked_account=true`. 3. Review DAAD and HEC Overseas listings and official URLs. | *Alt:* Pakistani university-internal scholarship displays explicit `BR-007` warning (not valid alone for visa proof). | Student identifies eligible scholarships. |
| **UC-04** | **Convert Grade (Bavarian Formula)** (`Student`) | None. | 1. Open Grade Calculator. 2. Select scale (`pk_pct` or `pk_cgpa`). 3. Enter `82% (max=100, minPass=50)`. 4. System computes `2.08` → `2.1 (Gut)`. | *Exc:* `obtained > max` returns `HTTP 422` validation error. | Converted German grade displayed. |
| **UC-05** | **Calculate Blocked Account** (`Student`) | Active `REGULATORY_VALUES` rate. | 1. Open *Sperrkonto* Calculator. 2. Select `12` months. 3. Enter qualifying HEC/DAAD stipend (or `0`). 4. System computes `€11,904` (`€992/mo`) and displays neutral provider list (`BR-012`). | *Alt:* Non-qualifying university scholarship does not reduce required balance (`BR-007`). | Financial target calculated with effective date. |
| **UC-06** | **View Conditional Document Procedures** (`Student`) | Profile qualification set. | 1. Open Documents & Authorities. 2. System renders conditional path: `BISE → IBCC → MOFA` (Bachelor) or `HEC → MOFA` (Master). 3. Police Certificate shown as conditional (`BR-006`). | *Exc:* Attempting MOFA guidance shows `HARD_BLOCKING` prerequisite warning (`BR-005`). | Student understands exact attestation sequence. |
| **UC-07** | **Manage Personal Journey & Checklist** (`Student`) | Active `USER_JOURNEYS`. | 1. View 4 milestones. 2. Mark `HEC Attestation` as `COMPLETED`. 3. System unblocks `MOFA Apostille` and updates completion %. | *Exc:* Trying to mark `MOFA Apostille` `COMPLETED` before `HEC` returns `HTTP 409 Conflict`. | Journey progress accurately updated. |
| **UC-08** | **Upload & Track Documents (Vault)** (`Student`) | Authenticated student. | 1. Select category (`PASSPORT`) and PDF ≤10 MB. 2. Backend validates MIME/size, computes SHA-256, renames to `LastName_FirstName_PASSPORT.pdf`, uploads to AES-256 S3. 3. Mark `READY_FOR_PORTAL`. | *Exc:* >10 MB or executable file rejected (`HTTP 422`). | Document encrypted in S3; readiness tracked. |
| **UC-09** | **Ask AI Assistant (Release 2)** (`Student`) | Release 2 Vector DB populated. | 1. Enter question (*"Can Lahore Honorary Consul issue a student visa?"*). 2. Backend strips PII, retrieves top-$k$ chunks. 3. LLM answers *"No, visas are handled by Embassy Islamabad"* with `pakistan.diplo.de` link. | *Alt:* Quetta fee query triggers `Verification Required` disclosure (`FR-AI-002`). | Cited, grounded answer rendered. |
| **UC-10** | **View Mission & Visa Rules** (`Student`) | `MISSIONS_PK` and `VISA_RULES` loaded. | 1. View assigned mission (Islamabad/Karachi) and Honorary Consul limits. 2. Review `digital.diplo.de/studium` rules (`€75` fee, mandatory uploads, 1 July 2025 remonstration abolition). | *Alt:* Quetta card highlights `Verification Required` and directs to Karachi CG. | Student has verified consular rules. |
| **UC-11** | **Monitor Scraper Health & Logs** (`Admin`) | Authenticated `ADMIN`. | 1. Trigger or inspect 4-bot run. 2. Review `CHANGE_LOG` SHA-256 diffs and `navigo_master_data.xlsx` staging output. 3. Inspect any `.gov.pk` SSL/HTTP errors. | *Exc:* Upstream HTTP 500 retains curated fallback data (`BR-014`). | Data freshness audited. |
| **UC-12** | **Manage Curated Baseline & Regulatory Values** (`Admin`) | Authenticated `ADMIN`. | 1. Open Admin Registry. 2. Update *Sperrkonto* monthly rate for new effective year with `source_url`. 3. System archives old value as `Historical` and logs to `AUDIT_LOG`. | *Exc:* Missing `source_url` blocks publish (`HTTP 422`). | Regulatory values safely versioned. |

### 8.3 Key Process & Interaction Diagrams

![Figure 4 — Student Onboarding Activity Diagram](diagrams_v2/fig4_onboarding_activity.png)

![Figure 5 — University & Programme Discovery Activity Diagram](diagrams_v2/fig5_university_discovery_activity.png)

![Figure 8 — Authentication & Onboarding Sequence Diagram](diagrams_v2/fig8_auth_sequence.png)

![Figure 9 — Document Vault Management Sequence Diagram](diagrams_v2/fig9_doc_management_sequence.png)

![Figure 10 — RAG AI Assistant Sequence Diagram (Release 2)](diagrams_v2/fig10_rag_sequence.png)

![Figure 12 — Pakistan → Germany Student Document Dependency Graph](diagrams_v2/fig12_dependency_graph.png)

---

## 9. System Constraints, Assumptions & Dependencies

- **Constraints:**
  - Release 1 corridor is strictly Pakistan → Germany (Bachelor's & Master's).
  - Four-member student development team capacity requires prioritizing deterministic core modules before AI/RAG.
  - No live German embassy appointment-booking API exists; `.gov.pk` portals exhibit intermittent SSL/HTTP 500 errors requiring curated fallback.
- **Assumptions:**
  - § 16b *AufenthG* remains the statutory basis for German student residence permits.
  - DAAD International Programmes JSON endpoint (`www2.daad.de`) remains publicly accessible.
  - Statutory figures (*Sperrkonto* €992/mo, visa €75) will be re-verified prior to each semester intake.
- **Dependencies:** PostgreSQL 16+, S3-compatible AES-256 storage, SMTP/email provider for OTPs, and (in Release 2) `pgvector` + external LLM/embedding API.

---

## 10. Risk Register

| Risk ID | Category | Description | Prob. | Impact | Severity | Mitigation | Contingency | Residual |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **RSK-01** | **Regulatory / Legal** | Student mistakes NAVIGO for an official embassy or licensed consultancy. | Med | Critical | **Critical** | Persistent disclaimers on all views; zero guarantee claims (`BR-015`). | Immediate UI banner prominence audit. | Low |
| **RSK-02** | **Data Staleness** | Annual *Sperrkonto* or fee changes render stored figures outdated. | High | High | **High** | Versioned `REGULATORY_VALUES` (`BR-011`) + `last_verified_at` badges + daily `visa_rules_bot` checks. | Admin manual override via `FR-DM-001`. | Low-Med |
| **RSK-03** | **AI Hallucination** | Release 2 RAG invents unverified fees or false APS Pakistan claims. | Med | High | **High** | Release 2 gated behind verified DB; strict chunk-only prompting + `Verification Required` alerts (`FR-AI-002`). | Disable AI endpoint and fall back to deterministic Release 1 search. | Low |
| **RSK-04** | **PII / Vault Breach** | Unauthorized access to student passports or transcripts. | Low | Critical | **High** | AES-256 S3 encryption, PostgreSQL RLS, Argon2id, zero PII to LLMs (`BR-016`). | Revoke presigned URLs, rotate keys, notify affected users. | Low |
| **RSK-05** | **Upstream Portal Blocks** | `.gov.pk` SSL errors or `.de` WAF rate-limiting breaks scrapers. | High | Med | **Medium** | Polite delays (`≥1.5s`), `robots.txt` compliance, curated YAML baseline fallback (`BR-014`). | Admin updates curated YAML manually. | Low |
| **RSK-06** | **Team Scope Creep** | 4-member team over-builds Release 2/3 features before MVP works. | High | High | **High** | Strict 3-stage release gating; Release 1 excludes RAG/automation complexity. | Defer non-P1 items to Release 2 backlog. | Low-Med |

---

## 11. Acceptance Criteria & Verification Plan

### 11.1 Release 1 (MVP) Acceptance Gates
1. **Functional Gate:** 100% of Release 1 **P1** requirements (`FR-AUTH-001`..`004`, `FR-UNI-001`, `FR-PROG-001`..`002`, `FR-SCHOL-001`..`002`, `FR-DOC-001`..`002`, `FR-VISA-001`..`002`, `FR-FIN-001`..`002`, `FR-JRN-001`..`002`, `FR-VLT-001`..`002`, `FR-DM-001`) pass automated and manual acceptance tests.
2. **Domain Rule Gate:** Zero APS Pakistan references (`BR-001`); 100% accurate Islamabad/Karachi routing (`BR-002`); `HARD_BLOCKING` MOFA dependency enforced (`BR-005`); Bavarian formula & *Sperrkonto* test vectors pass.
3. **Security & Isolation Gate:** Cross-user RLS isolation tests pass; file upload MIME/size validation passes; account deletion removes DB + S3 artifacts.

### 11.2 Release 2 (RAG & Automation) Acceptance Gates
1. **RAG Grounding Evaluation:** Across a 30-question Pakistani-student benchmark set, ≥ 95% of answers cite valid `source_url` links, 0% invent APS Pakistan or unverified fees, and 100% of `Verification Required` topics (e.g., Quetta HC fees) trigger uncertainty disclosures.
2. **Incremental Sync Gate:** Modifying 1 document in `CHANGE_LOG` updates only that document's chunks in `RAG_CHUNKS`.

---

## 12. Three-Stage Release Roadmap

| Stage | Scope & Modules | Primary Objective |
| :--- | :--- | :--- |
| **Release 1 — MVP (Core Platform)** | `AUTH`, `UNI`, `PROG`, `SCHOL`, `DOC`, `VISA`, `FIN`, `JRN`, `VLT`, `DM` (curated loader + manual Excel import). | Deliver a reliable, 100% deterministic self-service platform for Pakistani Bachelor's & Master's applicants targeting Germany. |
| **Release 2 — Intelligent Layer** | `AI` (Citation-Grounded RAG Assistant), automated `DM` cron scheduling, `ChangeTracker` SHA-256 incremental vector sync. | Layer evidence-grounded conversational assistance and automated freshness monitoring onto the verified data foundation. |
| **Release 3 — Expansion** | Additional destination corridors, PWA/mobile enhancements, deadline notification digests, institutional analytics. | Scale validated architecture beyond Germany once core corridor metrics are proven. |

---

## 13. Verified Official Citations & References

| Ref ID | Institution / Authority | Topic Covered | Official URL | Verified Status |
| :--- | :--- | :--- | :--- | :--- |
| **REF-01** | German Missions in Pakistan | Consular Services Overview | https://pakistan.diplo.de/pk-en/service | Verified (2026-11-30) |
| **REF-02** | German Missions in Pakistan | Student Visa Guide | https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104 | Verified (2026-11-30) |
| **REF-03** | German Federal Foreign Office | Consular Services Portal (Study) | https://digital.diplo.de/studium | Verified (2026-11-30) |
| **REF-04** | German Missions in Pakistan | Financing Your Stay (*Sperrkonto* €992/mo) | https://pakistan.diplo.de/pk-en/service/1995528-1995528 | Verified (2026-11-30; re-verify annually) |
| **REF-05** | German Missions in Pakistan | Visa Fees (€75) & Remonstration Abolition (1 Jul 2025) | https://pakistan.diplo.de/pk-en/service/2208622-2208622 | Verified (2026-11-30) |
| **REF-06** | German Missions in Pakistan | Legalisation Suspension & *Amtshilfe* | https://pakistan.diplo.de/pk-en/service/legal-uess-1680522 | Verified (2026-11-30) |
| **REF-07** | German Embassy Islamabad | Mission Profile & Jurisdiction | https://pakistan.diplo.de/pk-en/vertretungen/botschaft | Verified (2026-11-30) |
| **REF-08** | German Consulate General Karachi | Mission Profile & Jurisdiction | https://pakistan.diplo.de/pk-en/vertretungen/generalkonsulat1 | Verified (2026-11-30) |
| **REF-09** | German Federal Foreign Office | Honorary Consuls (Lahore & Quetta) | https://pakistan.diplo.de/pk-en/vertretungen/honorarkonsuln | Quetta flagged `Verification Required` |
| **REF-10** | German Federal Law (*AufenthG*) | § 16b Residence Permit for Study | https://www.gesetze-im-internet.de/aufenthg_2004/__16b.html | Verified (2026-11-30) |
| **REF-11** | DAAD | International Programmes Database & API | https://www2.daad.de/deutschland/studienangebote/international-programmes/en/ | Verified (2026-11-30) |
| **REF-12** | DAAD & DAAD Pakistan | Scholarships & Pakistan Funding | https://www.daad.pk/en/find-funding/ | Verified (2026-11-30) |
| **REF-13** | DFG | DFG Funding Atlas (*Förderatlas*) | https://www.dfg.de/en/research_funding/funding_atlas/ | Verified (2026-11-30) |
| **REF-14** | *uni-assist e.V.* | Admission Check & VPD Guidelines | https://www.uni-assist.de/en/tools/check-university-admission/ | Verified (2026-11-30) |
| **REF-15** | HEC Pakistan | Online Degree Attestation System (DAS) | https://www.hec.gov.pk/english/services/students/das/Pages/Degree-Attestation.aspx | Verified (2026-11-30) |
| **REF-16** | HEC Pakistan | HEC Overseas & National Scholarships | https://scholarship.hec.gov.pk/ | Verified (2026-11-30) |
| **REF-17** | IBCC Pakistan | Matric/Inter Attestation Process & FAQs | https://ibcc.edu.pk/attestation-application-process/ | Verified (2026-11-30) |
| **REF-18** | MOFA Pakistan | Apostille Checklist & FALO Attestation | https://attestation.mofa.gov.pk/apostille-checklist | SSL chain issue; curated baseline |
| **REF-19** | NADRA Pakistan | CNIC, NICOP & Family Registration Certificate | https://www.nadra.gov.pk/identityDocument/certificates/frc | Verified (2026-11-30) |

---

## 14. Glossary & Appendices

### 14.1 Glossary
- **Anmeldung:** Mandatory municipal address registration in Germany within 14 days of arrival (§ 17 *BMG*).
- **Amtshilfe:** Administrative assistance verification of Pakistani public documents requested by German authorities due to suspended formal legalisation.
- **AufenthG (§ 16b):** German Residence Act section governing residence permits for study purposes.
- **BISE / IBCC:** Board of Intermediate and Secondary Education / Inter Boards Coordination Commission (Pakistan).
- **HEC:** Higher Education Commission of Pakistan (e-Attestation for university degrees/transcripts).
- **MOFA:** Ministry of Foreign Affairs, Pakistan (Apostille & FALO attestation).
- **Sperrkonto:** Blocked bank account proving sufficient financial means for a German student visa.
- **uni-assist / VPD:** Centralized German credential evaluation service and *Vorprüfungsdokumentation*.

### 14.2 Appendix A: Core REST API Endpoints (`/api/v1`)
- `GET /api/v1/health` — Service & database health check
- `POST /api/v1/auth/register`, `/verify-otp`, `/login`, `/logout`, `/reset-password`
- `GET/PUT /api/v1/profile`, `POST /api/v1/profile/onboard`, `GET /api/v1/profile/export`, `DELETE /api/v1/profile`
- `GET /api/v1/universities`, `GET /api/v1/courses`, `GET /api/v1/scholarships`
- `GET /api/v1/missions`, `GET /api/v1/visa-rules`, `GET /api/v1/pakistan-authorities`
- `POST /api/v1/tools/bavarian-grade`, `POST /api/v1/tools/sperrkonto`
- `GET /api/v1/journey`, `PUT /api/v1/checklist/{item_id}`
- `GET/POST/PUT/DELETE /api/v1/vault/documents`
- `POST /api/v1/rag/query` *(Release 2)*
- `GET/PUT /api/v1/admin/regulatory-values`, `POST /api/v1/admin/pipeline/run`

---
*End of Document — NAVIGO SRS v2.0 (IEEE Std 830-1998)*
