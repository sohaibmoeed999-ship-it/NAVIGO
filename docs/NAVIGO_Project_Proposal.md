# NAVIGO
**From Plans to Possibilities**

### PROJECT PROPOSAL
**Verified Global Mobility Intelligence and Journey Management Platform**
Pakistan to Germany | Bachelor’s and Master’s Higher Education

Institute of Data Science — University of Engineering and Technology (UET), Lahore  
**Submitted to:** Sir Haris Kayani

| Team member | Registration no. |
| :--- | :--- |
| Ubaid Ur Rahman | 2025-DS-97 |
| Azlan Khurshid | 2025-DS-59 |
| Sohaib Shahid | 2025-DS-92 |
| Muhammad Abdullah | 2025-DS-111 |

---

## 1. Executive Summary
NAVIGO is an independent, self-service platform that helps Pakistani students plan and manage higher education journeys to Germany. It combines source-transparent university and programme information, scholarships, academic eligibility guidance, documentation procedures, financial planning, visa guidance and post-arrival orientation into a personalized, dependency-aware roadmap. Its purpose is to turn fragmented information into actionable steps, not to replace official authorities.

The proposed platform establishes the deterministic core using curated and reviewed relational data. It includes a private document vault, regulatory registry, administrative verification and progress tracking. Scheduled source monitoring and citation-grounded Retrieval-Augmented Generation (RAG) complement the core platform, which remains functional without an LLM.

## 2. Problem Statement
Pakistani students must coordinate information across universities, scholarship providers, Pakistani documentation authorities and German diplomatic institutions. Requirements vary by qualification, programme, intake, jurisdiction and personal circumstances. Scattered and outdated guidance can cause missed deadlines, unnecessary expenses and incorrect procedural sequences. Students also need continuity after arrival, rather than guidance that ends at visa issuance.

## 3. Aim and Objectives
To provide a reliable, structured and personalized self-service environment for managing the Pakistan-to-Germany higher-education journey.

- Centralize university, programme, scholarship, authority and regulatory information with official references.
- Identify applicable requirements from student profiles and model prerequisite-dependent procedures.
- Provide academic and financial planning tools with transparent assumptions.
- Generate personalized checklists and track progress across four milestones.
- Provide citation-grounded AI assistance and monitored institutional data updates.
- Protect private student documents and maintain reviewable data and regulatory history.

## 4. Project Scope and Functional Modules

| Module | Capabilities |
| :--- | :--- |
| **Accounts and profiles** | Email OTP, secure authentication, academic background, degree target and residence-based jurisdiction. |
| **University and programme discovery** | Search, filters, official programme links, admission requirements, fees, intakes, shortlist and comparison. |
| **Scholarships** | Eligibility, coverage, deadlines and applicable financial-proof guidance. |
| **Document intelligence** | Conditional BISE, IBCC, HEC, MOFA and NADRA procedures; issuing authority, prerequisites, supporting documents, published fees and processing times. |
| **Regulatory registry and visa guidance** | Mission jurisdiction, official application routes, versioned requirements and verification warnings. |
| **Calculators** | Modified Bavarian grade conversion and blocked-account planning using applicable, configurable inputs. |
| **Journey management** | Four milestones, conditional checklists, prerequisite enforcement, progress and next actions. |
| **Document vault** | Private validated uploads, encrypted storage, readiness tracking and authorized access/deletion. |
| **Administration** | Curated data, staging/import, source metadata, review, versioning and audit history. |
| **Automated data collection** | Four domain bots, scheduled retrieval, normalized staging, SHA-256 change detection and controlled publication. |
| **AI assistant** | Retrieval from approved knowledge, source citations, uncertainty disclosure and incremental vector updates. |

The catalogue covers German universities, Bachelor’s and Master’s programmes across multiple disciplines, and relevant German and Pakistani scholarships. Coverage will grow as records are collected and verified.

## 5. Student Journey and Practical Working

| Milestone | Student activities |
| :--- | :--- |
| **1. Identity and academic preparation** | Profile, qualification assessment, grade conversion and applicable documentation/attestation. |
| **2. University application and admission** | Programme discovery, scholarship exploration, shortlist, application requirements and deadlines. |
| **3. Financial proof and consular visa** | Financial planning, mission routing, visa documentation and pre-departure preparation. |
| **4. Arrival and residence formalities** | Orientation and checklist guidance for Anmeldung, enrollment, insurance and student residence permits. Detailed local workflows expand as verified data becomes available. |

**Example:** A Pakistani Bachelor’s graduate targeting a German Master’s programme enters their qualifications and preferences, compares programmes, reviews applicable admission requirements, and receives a tailored checklist. Where attestation is required, the relevant prerequisite tasks are ordered before dependent tasks. The student records application and admission progress, prepares financial and visa documents, and receives post-arrival guidance. Official applications and decisions remain with the competent institutions.

Tasks are represented as a directed acyclic graph (DAG). Hard prerequisites block invalid completion; independent tasks may proceed in parallel. Conditional tasks appear only when applicable. The system tracks user-reported progress, not official application status unless an authorized integration is available.

## 6. Data Science Contribution and Information Governance
NAVIGO’s primary technical contribution is the conversion of heterogeneous institutional information into structured, reusable, source-linked records. Data preparation involves collection, parsing, cleaning, normalization, deduplication, validation and review. Excel staging supports inspection before controlled database import. Four domain-specific collection bots are proposed: `university_bot`, `scholarship_bot`, `visa_rules_bot` and `pakistan_docs_bot`. The bots support scheduled collection and SHA-256 change detection, with manual collection as a fallback. Changes are staged for review before publication.

**Information lifecycle:** official sources → collection → normalization → staging → validation and review → approved database → personalized guidance. Records retain source URL, authority, verification status, retrieval/review dates and effective dates where relevant. Unavailable or conflicting information is flagged. Retrieval is not verification. Regulatory values are versioned rather than hard-coded; changes are reviewed before publication.

## 7. Proposed Architecture and Technology

| Layer | Technology and responsibility |
| :--- | :--- |
| **Frontend** | Next.js, TypeScript, Tailwind CSS — responsive student and admin interfaces. |
| **Backend** | Python, FastAPI, SQLAlchemy, Alembic — REST API, authentication, rules and workflows. |
| **Database** | PostgreSQL — structured public knowledge, regulatory history and isolated private records. |
| **Document storage** | Private S3-compatible storage — encrypted objects and short-lived authorized access URLs. |
| **Data preparation** | Python, Requests, BeautifulSoup, Pandas, OpenPyXL — collection, normalization and reviewable staging. |
| **AI and change monitoring** | SHA-256 change tracking, pgvector, embeddings and RAG — monitored updates and evidence-grounded answers. |

**Conceptual flow:** Official sources → reviewed staging → PostgreSQL → FastAPI → student/admin web interface. Private document objects are stored separately and accessed through authorized backend operations. The AI layer retrieves approved public knowledge, not private vault documents.

## 8. Security, Privacy and Operational Boundaries
- Argon2id password hashing, protected session cookies, OTP expiry, rate limiting and role-based authorization.
- Backend ownership checks and PostgreSQL row-level security for private records; TLS in transit and AES-256 server-side encryption for vault objects.
- File type, signature and size validation; short-lived presigned URLs; account and document deletion controls with documented retention.
- Server-side encryption is not end-to-end encryption. Authorized infrastructure access must be restricted and audited.
- NAVIGO does not issue visas or documents, submit official applications, guarantee outcomes or provide legal representation.

## 9. Methodology and Product Roadmap
The project follows a data-first iterative and incremental approach: requirements and domain modelling, source inventory and data preparation, database and backend, frontend and workflow integration, security and acceptance testing, and release validation.

| Release | Scope |
| :--- | :--- |
| **1 — Initial platform** | Complete Pakistan–Germany platform: discovery, conditional workflows, calculators, journey, vault, residency guidance, verified data, scheduled collection, SHA-256 monitoring and citation-grounded RAG. |
| **2 — Expansion** | Additional countries and mobility categories, deeper local workflows, notifications, mobile applications, analytics and potential partnerships. |

The RAG assistant retrieves relevant approved knowledge and generates source-linked answers with uncertainty disclosures. Personal documents and sensitive identifiers remain outside shared indexing and external AI calls. RAG reduces but does not eliminate hallucinations.

## 10. Testing and Success Criteria
- Search and filters return relevant records with official links and verification metadata.
- Representative qualification and jurisdiction cases produce applicable checklists; invalid prerequisite completion is rejected.
- Calculators pass test vectors and use active versioned inputs.
- Cross-user document access is denied; uploads and deletion are tested.
- Administrative updates retain source metadata, history and audit records; unreviewed changes are not silently published.
- Evaluate scraper normalization, change detection, RAG citation validity, unsupported claims and uncertainty handling.
- Responsive interfaces and core API performance are tested. Performance and concurrency targets will be validated through controlled load testing.

## 11. Risks and Mitigation

| Risk | Mitigation |
| :--- | :--- |
| **Outdated or unavailable sources** | Review dates, versioned records, curated fallbacks and explicit uncertainty. |
| **Incorrect extraction or rules** | Schema validation, representative domain cases and administrative review. |
| **Privacy exposure** | Least privilege, ownership checks, private storage and security testing. |
| **Scope exceeds capacity** | Incremental delivery and acceptance gates; prioritize the Pakistan–Germany corridor. |
| **Restricted automated access** | Respect source terms, robots.txt and rate limits; use permitted or manual alternatives. |

## 12. Expected Deliverables and Impact
Expected deliverables include a responsive web application, REST API, relational schema and migrations, reviewed baseline datasets, administrative data management, personalized journey engine, calculators, private document vault, automated collection bots, change monitoring, citation-grounded RAG assistant, test evidence and project documentation. NAVIGO aims to reduce avoidable confusion and make self-directed study planning more accessible. Its distinction from a general chatbot is persistent journey management, conditional rules, maintained structured data and source transparency. No admission or visa outcome is guaranteed.

## 13. Official Reference Directory
- German Missions in Pakistan — https://pakistan.diplo.de/
- Consular Services Portal — https://digital.diplo.de/
- DAAD — https://www.daad.de/ and https://www.daad.pk/
- uni-assist — https://www.uni-assist.de/
- HEC — https://www.hec.gov.pk/
- IBCC — https://ibcc.edu.pk/
- MOFA — https://mofa.gov.pk/
- NADRA — https://www.nadra.gov.pk/
- German residence law, §16b — https://www.gesetze-im-internet.de/aufenthg_2004/__16b.html
- Official university programme and relevant municipal authority websites.

The reference directory identifies relevant institutional sources. Current requirements, fees, deadlines and jurisdiction rules must be verified before publication.

## 14. Conclusion
NAVIGO brings together verified mobility information, personalized rules and continuous journey management in a single self-service product. The platform combines a data-centered foundation with automated source monitoring and evidence-grounded AI for Pakistani students pursuing higher education in Germany. Future expansion will extend this foundation to additional mobility corridors.
