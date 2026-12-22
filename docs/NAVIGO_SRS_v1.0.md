# NAVIGO — Verified Global Mobility Intelligence & Journey Management Platform

## Software Requirements Specification (SRS)

| Metadata | Value |
| :--- | :--- |
| **Document Title** | NAVIGO — Software Requirements Specification |
| **Version** | 1.0 |
| **Date** | November 30, 2026 |
| **Standard** | IEEE Std 830-1998 (IEEE Recommended Practice for Software Requirements Specifications) |
| **Classification** | Internal / Engineering & Academic Baseline |
| **Target Corridor (v1.0)** | Pakistan → Germany — Higher Education (Bachelor's & Master's, § 16b *AufenthG*) |
| **Operating Model** | 100% Self-Service Digital Platform (Zero Human Consultancy) + Citation-Grounded RAG AI Assistant |

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Overall Description](#2-overall-description)
3. [Specific Requirements — Classification & Priorities](#3-specific-requirements--classification--priorities)
4. [Functional Requirements](#4-functional-requirements)
5. [Non-Functional Requirements](#5-non-functional-requirements)
6. [External Interface Requirements](#6-external-interface-requirements)
7. [Data Requirements & Logical Data Model](#7-data-requirements--logical-data-model)
8. [System Design Diagrams & Use Cases](#8-system-design-diagrams--use-cases)
9. [System Constraints, Assumptions & Dependencies](#9-system-constraints-assumptions--dependencies)
10. [Risk Register](#10-risk-register)
11. [Acceptance Criteria & Verification Plan](#11-acceptance-criteria--verification-plan)
12. [Verified Official Citations & References](#12-verified-official-citations--references)
13. [Appendices](#13-appendices)

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the complete functional, non-functional, data, interface, and verification requirements for **NAVIGO — Verified Global Mobility Intelligence & Journey Management Platform (Version 1.0)**. It serves as the authoritative engineering contract between product owners, UI/UX designers, full-stack developers, data engineers, and QA testers.

NAVIGO is designed from the ground up as an independent, self-service platform for Pakistani students pursuing Bachelor's or Master's degrees in Germany. Every requirement in this document is grounded in official German and Pakistani institutional rules, our automated multi-bot data collection pipeline, and our incremental Retrieval-Augmented Generation (RAG) architecture.

### 1.2 Scope
Applying to a German university from Pakistan involves navigating two separate regulatory worlds simultaneously: Pakistani academic and civil verification bodies (BISE, IBCC, HEC, MOFA, NADRA) and German academic and consular institutions (universities, *uni-assist*, *Sperrkonto* providers, and the German Missions in Islamabad, Karachi, Lahore, and Quetta). Information online is fragmented, frequently outdated, and often gatekept by paid human consultants.

NAVIGO solves this by combining deterministic self-service tools, curated and continuously scraped official datasets, and a citation-grounded RAG AI assistant.

#### 1.2.1 In Scope (Release v1.0 — Pakistan → Germany)
- **100% Self-Service Student Platform:** Zero human lawyers, zero immigration agents, and zero manual consultant review tiers.
- **Curated Top 50 German Universities:** Institutionally ranked via the German Research Foundation's **DFG Funding Atlas (*Förderatlas*)**, the **German Excellence Strategy**, **TU9**, **German U15**, and **UAS7**, covering both English-taught and German-taught degrees.
- **Multi-Discipline Degree Catalogue:** 2,141+ Bachelor's and Master's programmes across 237+ academic disciplines sourced from DAAD's official International Programmes database.
- **Dual-Country Scholarship Directory:** German funding opportunities (DAAD, Deutschlandstipendium, foundations) alongside Pakistani scholarships (HEC Overseas/Joint), explicitly enforcing the German Embassy rule on accepted financial proof.
- **Pakistan-Specific Attestation & Mission Routing:** Exact workflows for BISE → IBCC, HEC e-Services, MOFA Apostille, NADRA, conditional Police Character Certificates, and jurisdiction-aware routing across Islamabad, Karachi, Lahore, and Quetta.
- **Eligibility & Financial Calculators:** Modified Bavarian Grade Converter and *Sperrkonto* (Blocked Account) Financial Proof Calculator.
- **Personalized 4-Milestone Journey & Document Vault:** Dependency-aware checklists and encrypted personal document storage.
- **RAG-Based AI Assistance Module:** Conversational Q&A powered by a Vector Database trained strictly on NAVIGO's verified official corpus, returning clickable source citations.
- **Background Scraper Team & Incremental RAG Sync:** Four automated bots (`university_bot`, `scholarship_bot`, `visa_rules_bot`, `pakistan_docs_bot`) with SHA-256 change detection, Excel staging (`navigo_master_data.xlsx`), and incremental Vector DB updates.

#### 1.2.2 Out of Scope (Deferred to Future Releases)
- Human legal representation, paid application filing, or manual consultant review.
- Non-student work immigration pathways (EU Blue Card, *Chancenkarte* / Opportunity Card) as primary flows.
- Corridors outside Pakistan → Germany (e.g., India, Bangladesh, Nigeria).
- Native iOS and Android mobile apps (v1.0 is a responsive web application).
- Automated booking or bypassing of German Consular Services Portal / RK-Termin queues.

### 1.3 Definitions, Acronyms & Abbreviations

| Term | Definition |
| :--- | :--- |
| **Anmeldung** | Mandatory municipal address registration in Germany within 14 days of arrival (§ 17 *BMG*). |
| **Amtshilfe** | Official verification request by a German authority through a German Mission to verify Pakistani public documents (used because formal legalisation is suspended). |
| **AufenthG** | *Aufenthaltsgesetz* — German Residence Act; § 16b governs student residence permits. |
| **BISE / IBCC** | Board of Intermediate and Secondary Education / Inter Boards Coordination Commission (Pakistan; attests Matric/SSC & Inter/HSSC). |
| **DAAD** | *Deutscher Akademischer Austauschdienst* — German Academic Exchange Service. |
| **DFG Förderatlas** | Tri-annual official research funding ranking of German universities published by the *Deutsche Forschungsgemeinschaft*. |
| **FRC** | Family Registration Certificate issued by NADRA. |
| **HEC** | Higher Education Commission of Pakistan (e-Attestation System for university degrees and transcripts). |
| **MOFA** | Ministry of Foreign Affairs, Pakistan (Apostille & FALO document attestation). |
| **NADRA** | National Database and Registration Authority (CNIC, NICOP, FRC). |
| **RAG** | Retrieval-Augmented Generation — AI architecture that retrieves verified vector chunks before generating cited answers. |
| **RLS** | PostgreSQL Row-Level Security for strict per-user data isolation. |
| **Sperrkonto** | Blocked bank account proving sufficient living means (€992/month or €11,904/year as of 1 Jan 2025). |
| **Studienkolleg** | German preparatory course for students whose secondary qualification (e.g., HSSC) is not directly equivalent to the German *Abitur*. |
| **TU9 / U15 / UAS7** | Leading alliances of German Technical Universities (TU9), research-intensive comprehensive universities (U15), and Universities of Applied Sciences (UAS7). |
| **uni-assist / VPD** | Central credential evaluation service and *Vorprüfungsdokumentation* (Preliminary Review Documentation). |
| **Zulassungsbescheid** | Official admission letter from a German university. |

---

## 2. Overall Description

### 2.1 Product Perspective
NAVIGO is an independent, self-contained web platform built around two tightly coupled engines:
1. **A Deterministic Mobility Core:** A relational PostgreSQL database and Next.js/FastAPI application delivering structured university/course search, grade conversion, blocked-account calculation, mission jurisdiction routing, and dependency-enforced checklists.
2. **A Continuous Intelligence & RAG Pipeline:** A Python-based background scraper team that monitors official German and Pakistani portals, stages verified data in Excel (`navigo_master_data.xlsx`) for auditability, detects content changes via SHA-256 hashing, and incrementally updates the RAG Vector Database so the AI assistant never relies on stale rules.

### 2.1.1 System Context & Architecture Diagram
![Figure 2.1 — NAVIGO System Context & RAG Data Pipeline Architecture](diagrams/fig1_system_context.png)

```mermaid
flowchart LR
    S["Pakistani Student (Bachelor's / Master's)"] -->|HTTPS / JWT| FE["Next.js Web Frontend"]
    A["NAVIGO Data Admin"] -->|Audit & Excel Review| FE
    FE -->|REST JSON| API["FastAPI Backend"]
    API -->|SQL + RLS| DB[("PostgreSQL 16+")]
    API -->|Semantic Search| VDB[("RAG Vector DB")]
    API -->|Signed URLs| S3[("AES-256 Document Vault")]
    VDB -->|Context Chunks Only| LLM["Citation-Grounded LLM"]
    BOTS["4-Bot Scraper Team (Daily/Weekly)"] -->|Excel + SHA-256 Diff| XLS["navigo_master_data.xlsx & ChangeTracker"]
    XLS -->|Incremental Sync| VDB
    XLS -->|Curated Load| DB
    BOTS -.->|Polite HTTP + robots.txt| EXT["DAAD API, 50 .de Portals, HEC, IBCC, MOFA, pakistan.diplo.de"]
```

### 2.2 User Classes & Characteristics
- **UCLS-01 — Pakistani Bachelor's Applicant:** Typically holds HSSC (FSc/ICS/FA) or A-Levels. Needs BISE → IBCC → MOFA attestation clarity, Bavarian grade conversion, *Studienkolleg* vs. direct-entry guidance, and English/German Bachelor's discovery.
- **UCLS-02 — Pakistani Master's Applicant:** Holds a 4-year Bachelor's (16-year education) or Master's degree. Needs HEC e-Services → MOFA Apostille sequencing, DAAD/HEC scholarship discovery, *uni-assist* vs. direct portal routing, *Sperrkonto* setup, and Consular Services Portal (`digital.diplo.de/studium`) checklist guidance.
- **UCLS-03 — NAVIGO Data Administrator:** Maintains the curated baseline (`top_50_universities.yaml`, `curated_pakistan_missions_and_docs.yaml`), reviews Excel staging outputs, monitors scraper health logs, and resolves `Verification Required` flags.

### 2.3 Operating Environment
- **Frontend:** Next.js 14+ (App Router), TypeScript, Tailwind CSS; supports modern desktop and mobile browsers (Chrome, Firefox, Safari, Edge).
- **Backend API:** Python 3.11+, FastAPI, Uvicorn ASGI, SQLAlchemy 2.0, Alembic.
- **Scraper & RAG Pipeline:** Python 3.11+ (`requests`, `beautifulsoup4`, `pandas`, `openpyxl`, `PyYAML`), SQLite/PostgreSQL state tracking, Qdrant or `pgvector` production Vector DB.
- **Primary Relational DB & Vault:** PostgreSQL 16+ with Row-Level Security (RLS) and S3-compatible AES-256 encrypted object storage.

### 2.4 Design & Implementation Constraints
- **DC-01 (100% Self-Service):** The platform shall not include human lawyer marketplaces, paid consultation booking, or manual visa filing services.
- **DC-02 (No Unverified Pakistani Gateways):** Because Pakistan does not have an APS office, the system shall never present APS Pakistan as a requirement.
- **DC-03 (Citation-Only RAG):** The AI Assistant shall answer strictly from retrieved vector chunks and attach clickable official `source_url` links; when evidence is missing or marked `Verification Required`, it must explicitly disclose the uncertainty.
- **DC-04 (Zero PII to External LLMs):** Student identity documents, passport numbers, and personal vault files shall never be transmitted to external LLM or embedding APIs.
- **DC-05 (Excel-First Staging & Polite Scraping):** Scraped datasets are staged to `navigo_master_data.xlsx` for schema validation before production database promotion; scrapers must enforce `robots.txt` and per-host rate limiting (`min_delay_seconds ≥ 1.5s`).
- **DC-06 (Mandatory Legal Disclaimer):** Every user-facing page and AI response must clearly state that NAVIGO is an independent informational tool and not a German or Pakistani government authority.

---

## 3. Specific Requirements — Classification & Priorities

Requirements use the prefixes **FR** (Functional), **NFR** (Non-Functional), **IR** (Interface), and **DR** (Data), prioritized as:
- **P1 (Must Have):** Essential for v1.0 launch.
- **P2 (Should Have):** High-value v1.0 enhancement.
- **P3 (Nice to Have):** Can be deferred without blocking v1.0 release.

---

## 4. Functional Requirements

### 4.1 Module 1: Authentication & User Profile
- **FR-1.1 (P1) — Registration & Login:** Users register and authenticate with email and password (`Argon2id` hash). Sessions use HTTP-only, `Secure`, `SameSite=Lax` JWT cookies. After 5 consecutive failed logins, the account enforces a 15-minute cooldown (`HTTP 429/403`).
- **FR-1.2 (P2) — Email Verification & Password Reset:** 6-digit OTP valid for 10 minutes (max 3 requests/hour per email). Password reset prohibits reusing the last 3 passwords.
- **FR-1.3 (P1) — Role-Based Access Control:** Supports `STUDENT` and `ADMIN` roles.
- **FR-1.4 (P1) — Student Onboarding & Jurisdiction Assignment:** Collects province/city of residence (`ICT`, `Punjab`, `KP`, `AJK`, `Gilgit-Baltistan`, `Sindh`, `Balochistan`), current qualification (`HSSC`, `A-Levels`, `BS 4-Year`, `Master`), target degree (`Bachelor` / `Master`), grading scale (`pk_pct`, `pk_cgpa`), and target intake (`Winter` / `Summer`). Automatically maps the student to **German Embassy Islamabad** or **German Consulate General Karachi** (plus nearby Honorary Consul advisory for Lahore/Sargodha or Quetta).

### 4.2 Module 2: Top 50 Universities & Multi-Discipline Course Directory
- **FR-2.1 (P1) — Ranked Top 50 University Catalogue:** Displays the 50 curated German universities selected via DFG *Förderatlas*, Excellence Strategy, TU9, U15, and UAS7. Each record shows city, federal state, institution type, EU/non-EU tuition status (explicitly flagging Baden-Württemberg `€1,500/sem` and TUM non-EU fees vs. `€0` public tuition-free states), application route (*uni-assist* / direct portal), English & German international programme counts, and official `.de` URL.
- **FR-2.2 (P1) — Multi-Discipline Programme Search:** Searches and filters **2,141+ Bachelor's and Master's programmes** across **237+ academic disciplines** (`field_of_study`), filterable by degree level (`Bachelor` / `Master`), teaching language (`English` / `German` / `Both`), discipline, university, tuition status, and intake semester (`Winter` / `Summer`).
- **FR-2.3 (P2) — Programme Detail & Deadline View:** Displays eligibility notes (English/German CEFR requirements), duration, deadline summaries, and direct link to the official DAAD/university programme page.

### 4.3 Module 3: German & Pakistani Scholarship Directory
- **FR-3.1 (P1) — Dual-Country Scholarship Catalogue:** Lists German scholarships (DAAD EPOS, STEM, Master's, *Deutschlandstipendium*, German foundations) and Pakistani scholarships (HEC Overseas, HEC-DAAD joint calls) with eligible degree levels, stipend amounts (`EUR` / `PKR`), health insurance coverage, and official portal links.
- **FR-3.2 (P1) — Visa Financial-Proof Compliance Flag:** Clearly marks whether a scholarship qualifies as official financial proof for a German student visa—explicitly enforcing the German Embassy rule that **HEC-awarded scholarships are accepted, whereas scholarships awarded solely by a Pakistani university are not sufficient**.

### 4.4 Module 4: German Missions, Visa Rules & Pakistan Document Authorities
- **FR-4.1 (P1) — Jurisdiction-Aware Mission Directory:** Displays verified profiles, addresses, public dealing hours, appointment channels, and service limitations for:
  - **German Embassy Islamabad** (ICT, Punjab, KP, AJK, Gilgit-Baltistan)
  - **German Consulate General Karachi** (Sindh, Balochistan)
  - **German Honorary Consul Lahore** (Lahore & Sargodha only — blocked-account forms & certified copies; *no* visas, passports, marriage, or German translation attestation)
  - **German Honorary Consul Quetta** (Balochistan — explicitly flagged `Verification Required` for local services/fees; refers student visa/blocked-account matters to Karachi)
- **FR-4.2 (P1) — Student Visa & Financial Rules Engine:** Presents the Consular Services Portal (`digital.diplo.de/studium`) workflow, mandatory document rule (previous degree certificates & transcripts must be uploaded even if marked optional), `€75` Category D fee (cash in PKR), `€992/month` (`€11,904/year`) blocked-account threshold, `€25` signature attestation fee, **1 July 2025 remonstration abolition**, and suspended public-document legalisation (*Amtshilfe* verification).
- **FR-4.3 (P1) — Pakistani Authority Guides:** Step-by-step procedures, portals, fees, and timelines for **HEC e-Services** (`Rs. 3,000/doc`), **IBCC** (`PKR 1,200/doc`, Appointment/Courier/Express), **MOFA Apostille** (requiring prior HEC/IBCC attestation), **NADRA** (`CNIC`, `NICOP`, `FRC`), and **conditional Police Character Certificate** guidance (explicitly not presented as a universal default unless requested by the portal/mission).

### 4.5 Module 5: Self-Service Eligibility & Financial Calculators
- **FR-5.1 (P1) — German Grade Calculator (Modified Bavarian Formula):** Converts Pakistani Percentage (`max=100`, default `minPass=50`), Pakistani CGPA (`max=4.0`, `minPass=2.0`), or custom scales using:
  $$N_{\text{German}} = 1 + 3 \times \frac{N_{\max} - N_d}{N_{\max} - N_{\min}}$$
  Clamps output to `1.0–4.0` and displays the German band (*Sehr gut* ≤1.5, *Gut* ≤2.5, *Befriedigend* ≤3.5, *Ausreichend* ≤4.0).
- **FR-5.2 (P1) — Blocked Account (*Sperrkonto*) Calculator:** Computes `max(0, (months × monthly_rate) - (scholarship_eur × scholarship_months))` using the latest versioned statutory rate (`€992/month` / `€11,904/year`), displays all recognized blocked-account providers neutrally without commercial bias, and notes the `€25` signature attestation requirement.

### 4.6 Module 6: Personalized Journey Engine & Document Vault
- **FR-6.1 (P1) — 4-Milestone Relocation Pipeline:**
  1. *Milestone 1: Identity & Academic Attestation* (NADRA/Passport → BISE/IBCC or HEC → MOFA Apostille)
  2. *Milestone 2: University Applications & Admission* (Course shortlist → *uni-assist* / Direct Portal → *Zulassungsbescheid*)
  3. *Milestone 3: Financial Proof & Consular Visa* (*Sperrkonto* / HEC Scholarship → Health Insurance → `digital.diplo.de/studium` → Islamabad/Karachi Appointment)
  4. *Milestone 4: Arrival & Residence Legalization* (*Anmeldung* within 14 days → *Aufenthaltstitel* § 16b)
- **FR-6.2 (P1) — Dependency-Enforced Smart Checklist:** Enforces `HARD_BLOCKING` prerequisites (e.g., HEC/IBCC before MOFA Apostille) and dynamically updates completion percentage.
- **FR-6.3 (P1) — Encrypted Document Vault:** Allows students to upload PDF, PNG, or JPEG scans (≤10 MB), computes SHA-256 integrity hashes, enforces standardized filenames (`LastName_FirstName_<Category>.<ext>`), and tracks user-managed readiness states (`NOT_UPLOADED`, `UPLOADED`, `READY_FOR_PORTAL`, `EXPIRED`).

### 4.7 Module 7: Citation-Grounded RAG AI Assistant
- **FR-7.1 (P1) — Semantic Retrieval & Grounded Answers:** Accepts natural-language student queries, retrieves top-$k$ relevant chunks from the RAG Vector DB (filtered optionally by domain: `universities`, `courses`, `scholarships`, `visa_rules`, `pakistan_docs`, `missions_pakistan`), and synthesizes answers strictly from retrieved evidence.
- **FR-7.2 (P1) — Mandatory Source Citations & Uncertainty Disclosure:** Every AI answer must return clickable `official_url` / `source_url` citations and `last_verified_at` timestamps. If the retrieved context carries a `Verification Required` flag or lacks sufficient evidence, the assistant must state that clearly instead of guessing.
- **FR-7.3 (P1) — Privacy Guardrail:** User-uploaded vault documents and PII are never indexed into the shared RAG store or sent to external LLM endpoints.

### 4.8 Module 8: Background Scraper Team, Excel Staging & Incremental RAG Sync
- **FR-8.1 (P1) — Multi-Bot Automated Scraping:** Runs four specialized bots respecting `robots.txt` and per-host delays:
  - `visa_rules_bot` (Daily) & `pakistan_docs_bot` (Daily)
  - `university_bot` (Weekly — Top 50 `.de` portals + 2,141-course DAAD API) & `scholarship_bot` (Weekly)
- **FR-8.2 (P1) — Excel Staging & Audit Trail:** Exports normalized sheets (`Universities`, `Courses`, `Scholarships`, `Visa_Rules`, `Pakistan_Documents`, `Missions_Pakistan`, `Change_Log`) to `data/excel/navigo_master_data.xlsx` prior to database promotion.
- **FR-8.3 (P1) — SHA-256 Change Detection & Incremental RAG Update:** `ChangeTracker` compares normalized SHA-256 content hashes against SQLite/PostgreSQL state (`document_state`), logs `added` / `modified` / `removed` events to `change_log`, and triggers `RagSynchronizer` to delete only stale chunks and re-embed only changed documents.

---

## 5. Non-Functional Requirements

- **NFR-1 (Performance):** First Contentful Paint ≤ 1.5s; REST API `p95` ≤ 200ms; RAG semantic query end-to-end ≤ 3.5s; supports ≥ 500 concurrent users.
- **NFR-2 (Security & Privacy):** TLS 1.3 in transit; AES-256 at rest for Document Vault; Argon2id password hashing; parameterized SQL only; CSP & XSS sanitization; PostgreSQL RLS enforcing strict tenant isolation; GDPR export and account deletion.
- **NFR-3 (Usability & Accessibility):** Responsive across Mobile (`<640px`), Tablet (`640–1024px`), and Desktop (`>1024px`); WCAG 2.1 Level AA compliance; persistent `"NAVIGO is NOT a government authority"` banner.
- **NFR-4 (Reliability & Maintainability):** 99.5% monthly uptime; daily automated PostgreSQL backups with 30-day retention; ≥ 80% backend unit test coverage (`pytest` / `unittest`); OpenAPI 3.0 docs via FastAPI; Alembic schema migrations.

---

## 6. External Interface Requirements

- **IR-1 (User Interface):** 6 primary navigation views — *Dashboard*, *Universities & Courses*, *Scholarships*, *Journey & Vault*, *Calculators & Missions*, and *AI Assistant & Official Sources* — plus Admin Data Audit panel.
- **IR-2 (Software & Storage Interfaces):** PostgreSQL 16+ via SQLAlchemy, S3-compatible presigned-URL object storage, Qdrant / `pgvector` Vector DB, and external official HTTP/JSON endpoints (`www2.daad.de`, `pakistan.diplo.de`, `hec.gov.pk`, `ibcc.edu.pk`, `uni-assist.de`).
- **IR-3 (Communication Interfaces):** Versioned RESTful JSON API over HTTPS (`/api/v1/...`) with rate limiting (5 req/min on auth endpoints, 100 req/min on standard endpoints).

---

## 7. Data Requirements & Logical Data Model

### 7.1 Entity-Relationship Diagram
![Figure 7.1 — NAVIGO Logical Data Model (Entity-Relationship Diagram)](diagrams/fig2_er_diagram.png)

```mermaid
erDiagram
    UNIVERSITIES ||--o{ COURSES : offers
    COURSES ||--o{ ADMISSION_REQS : requires
    MISSIONS_PK ||--o{ VISA_RULES : governs
    DOCUMENT_STATE ||--o{ CHANGE_LOG : logs
    DOCUMENT_STATE ||--o{ RAG_VECTOR_CHUNKS : embeds
    USERS ||--|| USER_PROFILES : has
    USERS ||--o{ USER_JOURNEYS : tracks
    USER_JOURNEYS ||--o{ CHECKLIST_ITEMS : contains
    USERS ||--o{ USER_DOCUMENTS : uploads
```

### 7.2 Core Data Volumes & Integrity Rules
- **Verified Seed Baseline (v1.0):** `50` ranked German universities, `2,141+` Bachelor/Master courses across `237+` disciplines, `49+` scholarship entries, `4` German Missions in Pakistan, `12+` Pakistan document authority records, and `300+` RAG vector chunks.
- **Integrity Rules:**
  - Every factual record must carry a valid `source_url` / `official_url` and `last_verified_at` timestamp.
  - Unconfirmed or conflicting official entries (e.g., Quetta telephone discrepancy, Lahore PKR attestation fees) must retain explicit `verification_status` flags (`Verified`, `Verification Required`, `Historical`).
  - Procedure dependencies must form a Directed Acyclic Graph (DAG) with zero cycles.

---

## 8. System Design Diagrams & Use Cases

### 8.1 Sequence Diagram: Onboarding, Journey Setup & RAG Query
![Figure 8.1 — Sequence Diagram: Onboarding, Journey Setup & RAG AI Query](diagrams/fig3_onboarding_rag_sequence.png)

### 8.2 Core Use Cases
- **UC-01 — Student Registration, Province Mapping & Journey Initialization:** Student registers, enters Punjab/Master's profile, receives automatic routing to **German Embassy Islamabad**, and gets a 4-milestone checklist (HEC → MOFA → *uni-assist* / Direct → *Sperrkonto* → Consular Services Portal).
- **UC-02 — Multi-Discipline Course & Scholarship Discovery:** Student filters 2,141 courses by `Degree=Master`, `Language=English`, `Field=Computer Science / Mechanical Engineering / Economics`, checks university non-EU tuition, and reviews DAAD/HEC scholarships.
- **UC-03 — Bavarian Grade & Blocked Account Self-Assessment:** Student converts `82%` Pakistani percentage (`max=100, minPass=50`) → `2.08 (2.1 Gut)` and calculates 12-month *Sperrkonto* (`€11,904` minus any HEC/DAAD stipend).
- **UC-04 — Citation-Grounded RAG AI Query:** Student asks about blocked-account attestation in Lahore; RAG retrieves the Lahore Honorary Consul & Financing chunks, explains the Deutsche Bank envelope procedure, flags that PKR fees must be confirmed by phone/email, and attaches clickable `pakistan.diplo.de` links.
- **UC-05 — Automated Scraper Diff & Incremental RAG Update:** `visa_rules_bot` detects a change on `pakistan.diplo.de/pk-en/service/1995528-1995528`, logs the SHA-256 diff in `Change_Log`, updates Excel, deletes stale vector chunks, and embeds the updated rule without manual intervention.

---

## 9. System Constraints, Assumptions & Dependencies

- **Constraints:** Corridor locked to Pakistan → Germany (v1.0); zero human consultancy; no live embassy appointment queue API exists; some Pakistani `.gov.pk` portals exhibit intermittent HTTP 500 or incomplete SSL chains requiring curated fallback + daily monitoring.
- **Assumptions:** § 16b *AufenthG* remains the legal basis for study permits; DAAD International Programmes API remains publicly accessible; *Sperrkonto* rates are temporally versioned to handle annual adjustments.
- **Dependencies:** PostgreSQL 16+, S3-compatible storage, Vector DB (`Qdrant` / `pgvector`), embedding/LLM API provider, and availability of official German and Pakistani portals.

---

## 10. Risk Register

| Risk ID | Category | Description | Severity | Mitigation |
| :--- | :--- | :--- | :--- | :--- |
| **RSK-01** | Regulatory | User mistakes NAVIGO for an official embassy or legal service | Critical | Persistent legal disclaimers on every page and AI response; zero guarantee claims. |
| **RSK-02** | Data Accuracy | Blocked-account thresholds, visa fees, or deadlines change | High | Daily `visa_rules_bot` & `pakistan_docs_bot` SHA-256 monitoring + incremental RAG sync + `last_verified_at` badges. |
| **RSK-03** | AI Hallucination | RAG assistant invents an unverified fee or false requirement (e.g., APS) | High | Strict prompt grounding to retrieved chunks only, mandatory `source_url` citations, and `Verification Required` flags. |
| **RSK-04** | Privacy / PII | Exposure of student passports or academic transcripts | High | AES-256 vault encryption, PostgreSQL RLS, and zero transmission of vault files to external AI APIs. |
| **RSK-05** | Technical | Upstream portal WAF blocks or `.gov.pk` SSL/500 errors | Medium | Polite rate-limiting (`robots.txt`), curated official baseline fallback (`curated_pakistan_missions_and_docs.yaml`), and admin error alerts. |

---

## 11. Acceptance Criteria & Verification Plan

Release v1.0 is accepted when all of the following pass:
1. All **P1** functional and non-functional requirements implemented and verified.
2. **Data Pipeline Gate:** 100% unit tests passing, 0 fatal errors across active sources, `50` ranked universities, `2,000+` multi-discipline courses, and verified Missions/HEC/IBCC/MOFA/NADRA baseline staged in `navigo_master_data.xlsx`.
3. **RAG Grounding Gate:** 100% of RAG responses include valid `source_url` citations; zero fabricated APS Pakistan references; zero PII leaked in LLM payloads.
4. **Security & Compliance Gate:** OWASP Top 10 checks clean, RLS tenant isolation verified, GDPR export/delete functional, and disclaimers visible on all views.

---

## 12. Verified Official Citations & References

All data in NAVIGO v1.0 is anchored to the following official German and Pakistani institutional sources:

| Ref ID | Institution / Authority | Topic Covered | Verified Official URL |
| :--- | :--- | :--- | :--- |
| **REF-01** | German Missions in Pakistan | Consular Services Overview & Visa Navigator | https://pakistan.diplo.de/pk-en/service |
| **REF-02** | German Missions in Pakistan | Student Visa (Consular Services Portal Guide) | https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104 |
| **REF-03** | German Federal Foreign Office | Consular Services Portal — Study Applications | https://digital.diplo.de/studium |
| **REF-04** | German Missions in Pakistan | Financing Your Stay (*Sperrkonto* €992/mo / €11,904/yr) | https://pakistan.diplo.de/pk-en/service/1995528-1995528 |
| **REF-05** | German Missions in Pakistan | General Visa Information, Fees (€75) & Remonstration | https://pakistan.diplo.de/pk-en/service/2208622-2208622 |
| **REF-06** | German Missions in Pakistan | Legalisation, Certified Study Copies & *Amtshilfe* | https://pakistan.diplo.de/pk-en/service/legal-uess-1680522 |
| **REF-07** | German Embassy Islamabad | Official Embassy Profile & Visitor Instructions | https://pakistan.diplo.de/pk-en/vertretungen/botschaft |
| **REF-08** | German Consulate General Karachi | Official Karachi Mission Profile (Sindh & Balochistan) | https://pakistan.diplo.de/pk-en/vertretungen/generalkonsulat1 |
| **REF-09** | German Federal Foreign Office | Honorary Consuls in Pakistan (Lahore & Quetta) | https://pakistan.diplo.de/pk-en/vertretungen/honorarkonsuln |
| **REF-10** | German Federal Law (*AufenthG*) | Section 16b — Residence Permit for Study | https://www.gesetze-im-internet.de/aufenthg_2004/__16b.html |
| **REF-11** | DAAD | International Programmes Database & API (2,141+ Courses) | https://www2.daad.de/deutschland/studienangebote/international-programmes/en/ |
| **REF-12** | DAAD & DAAD Pakistan | Scholarships Overview & Pakistan Funding Programmes | https://www.daad.pk/en/find-funding/ |
| **REF-13** | DFG (*Deutsche Forschungsgemeinschaft*) | DFG Funding Atlas (*Förderatlas*) Top 40 Ranking | https://www.dfg.de/en/research_funding/funding_atlas/ |
| **REF-14** | *uni-assist e.V.* | University Admission Check & Application Guidelines | https://www.uni-assist.de/en/tools/check-university-admission/ |
| **REF-15** | HEC Pakistan | Online Degree Attestation System (DAS) & e-Services | https://www.hec.gov.pk/english/services/students/das/Pages/Degree-Attestation.aspx |
| **REF-16** | HEC Pakistan | HEC Overseas & National Scholarships | https://scholarship.hec.gov.pk/ |
| **REF-17** | IBCC Pakistan | Matric/Inter Attestation Process, Rules & FAQs | https://ibcc.edu.pk/attestation-application-process/ |
| **REF-18** | MOFA Pakistan | Apostille Checklist & FALO Attestation Workflow | https://attestation.mofa.gov.pk/apostille-checklist |
| **REF-19** | NADRA Pakistan | CNIC, NICOP & Family Registration Certificate (FRC) | https://www.nadra.gov.pk/identityDocument/certificates/frc |

---

## 13. Appendices

### Appendix A: Core REST API Endpoints (v1.0)
- `GET /api/v1/health` — Service & database health check
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`
- `GET/PUT /api/v1/profile` — Student profile & automatic Islamabad/Karachi mission assignment
- `GET /api/v1/universities`, `GET /api/v1/courses` — Multi-facet search across 50 universities & 2,141+ courses
- `GET /api/v1/scholarships`, `GET /api/v1/missions`, `GET /api/v1/pakistan-docs`
- `POST /api/v1/tools/bavarian-grade`, `POST /api/v1/tools/sperrkonto`
- `GET /api/v1/journey`, `PUT /api/v1/checklist/{item_id}`
- `GET/POST/DELETE /api/v1/vault/documents`
- `POST /api/v1/rag/query` — Citation-grounded AI assistant endpoint

### Appendix B: Bavarian Grade Verification Test Cases
| Input Grade | Max | Min Pass | Expected German Grade | Classification |
| :--- | :--- | :--- | :--- | :--- |
| 82% (PK) | 100 | 50 | 2.08 → **2.1** | *Gut* · Good |
| 95% (PK) | 100 | 50 | 1.30 → **1.3** | *Sehr gut* · Very Good |
| 60% (PK) | 100 | 50 | 3.40 → **3.4** | *Befriedigend* · Satisfactory |
| 3.5 CGPA (PK) | 4.0 | 2.0 | 1.75 → **1.8** | *Gut* · Good |

### Appendix C: Pakistan → Germany Student Procedural Dependency Graph
![Figure C.1 — Pakistan -> Germany Student Procedural Dependency Graph](diagrams/fig4_pakistan_germany_dependency_graph.png)

```mermaid
flowchart TD
    A["[1] Signed Passport + NADRA CNIC / FRC"] --> B1["[2A] Bachelor's: BISE -> IBCC (PKR 1,200/doc)"]
    A --> B2["[2B] Master's: HEC e-Services (Rs. 3,000/doc)"]
    B1 -->|HARD_BLOCKING| C["[3] MOFA Apostille / FALO Attestation"]
    B2 -->|HARD_BLOCKING| C
    C --> D1["[4A] University Application (Direct / uni-assist VPD)"]
    C --> D2["[4B] Sperrkonto (EUR 11,904/yr) or HEC Scholarship"]
    D1 --> E["[5] Consular Services Portal (digital.diplo.de/studium) -> Islamabad or Karachi (EUR 75)"]
    D2 --> E
    E --> F["[6] Visa Issuance -> Travel -> Anmeldung (14 days) -> Aufenthaltstitel (§ 16b)"]
```

---
*End of Document — NAVIGO SRS v1.0 (IEEE Std 830-1998)*
