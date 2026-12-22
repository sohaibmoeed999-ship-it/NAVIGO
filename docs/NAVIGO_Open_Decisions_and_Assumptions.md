# NAVIGO — Open Decisions, Unverified Regulations & Assumptions Register

| Metadata | Value |
| :--- | :--- |
| **Document Title** | NAVIGO — Open Decisions & Assumptions Register |
| **Version** | 2.0 |
| **Date** | November 30, 2026 |
| **Status** | Living Governance Document (Requires 4-Member Team Sign-Off) |

---

## 1. Purpose
In accordance with rigorous requirements engineering standards, NAVIGO refuses to fabricate architectural decisions or present unverified regulatory figures as permanent facts. This register documents all **open product decisions**, **technical assumptions**, **unverified external regulations**, and **proposed performance targets** awaiting team or institutional verification.

---

## 2. Unverified External Regulations (`Verification Required`)

| Item ID | Authority / Topic | Current Status in Baseline | Verification Action Required | Target Owner |
| :--- | :--- | :--- | :--- | :--- |
| **UNV-01** | **German Honorary Consul Quetta** (`DE-PAK-QUETTA-HC`) | Telephone discrepancy (`+92 81 2872255` vs. `+92 333 7800803`), unspecified working days, and local fee schedule unconfirmed. | Contact Quetta Honorary Consul (`quetta@hk-diplo.de`) or Karachi Consulate General to confirm active services; currently refers students to Karachi. | Data Admin |
| **UNV-02** | **German Honorary Consul Lahore Fees** (`DE-PAK-LAHORE-HC`) | Blocked-account signature attestation & certified copy PKR fees fluctuate with exchange rates. | Confirm exact current PKR counter fee before publishing fixed PKR numbers; keep EUR statutory baseline (`€25`). | Data Admin |
| **UNV-03** | **2026/2027 *Sperrkonto* Statutory Rate** | Currently versioned at `€992/month` (`€11,904/year`) effective `2025-01-01`. | Re-verify `pakistan.diplo.de/pk-en/service/1995528-1995528` prior to Winter/Summer 2026/2027 intakes for any federal BAföG adjustment. | Data Admin |
| **UNV-04** | **MOFA Apostille Portal SSL & Fee Updates** | `attestation.mofa.gov.pk` and `apostille.mofa.gov.pk` exhibit SSL certificate chain errors for automated HTTP clients. | Manually verify Apostille fee and courier instructions (TCS/Gerry's) via browser and update `curated_pakistan_missions_and_docs.yaml`. | Data Admin |
| **UNV-05** | **Islamabad Embassy Seasonal Hours & Shuttle** | Seasonal hours (May–Sep vs. Oct–Apr) recorded from official directory. | Re-confirm Diplomatic Enclave shuttle rules before each semester peak. | Data Admin |

---

## 3. Open Product & Team Decisions (`Decision Required`)

| Decision ID | Question / Topic | Options Under Consideration | Recommended Default | Decision Deadline |
| :--- | :--- | :--- | :--- | :--- |
| **DEC-01** | **Release 1 Hosting Stack** | (A) Railway / Render + Managed Postgres + Cloudflare R2; (B) AWS EC2 + RDS + S3; (C) University VPS + Docker Compose + MinIO. | **(A)** Managed PaaS + R2 minimizes DevOps overhead for a 4-member student team. | Before Sprint 1 |
| **DEC-02** | **Release 2 Vector Store** | (A) `pgvector` inside existing PostgreSQL 16; (B) Separate Qdrant Cloud/container. | **(A)** `pgvector` avoids operating a second database engine. | Before Release 2 |
| **DEC-03** | **Release 2 LLM & Embedding Provider** | (A) Gemini API; (B) OpenAI API; (C) Local open-weights model. | **(A) or (B)** via provider-agnostic adapter with strict zero-PII stripping (`BR-016`). | Before Release 2 |
| **DEC-04** | **Email OTP Delivery Provider** | (A) Resend / Postmark free tier; (B) AWS SES; (C) University SMTP relay. | **(A)** Resend/Postmark for fast setup and deliverability. | Before Sprint 1 |
| **DEC-05** | **Course Catalogue Scope in MVP** | (A) Full 2,141 DAAD courses across 237 disciplines; (B) Filtered subset of Top 50 universities (~800 courses). | **(A)** Full 2,141 courses already scraped and staged in `navigo_master_data.xlsx`. | Confirmed |
| **DEC-06** | **Tenant Isolation Mechanism (`NFR-SEC-002`)** | (A) Application-layer `user_id` scoping in FastAPI repositories + automated cross-tenant tests; (B) PostgreSQL Row-Level Security (RLS) with per-request `SET LOCAL` pooling middleware. | **(A)** for Release 1 MVP simplicity and pooling safety; upgrade to **(B)** only if multi-tenant admin roles expand. | Before Sprint 1 |

---

## 4. Technical & Domain Assumptions

| Assumption ID | Statement | Impact if Invalidated |
| :--- | :--- | :--- |
| **ASM-01** | DAAD International Programmes JSON endpoint (`www2.daad.de/.../search.json`) remains publicly accessible without authentication. | `university_bot` falls back to curated `navigo_master_data.xlsx` snapshot until parser/API is updated. |
| **ASM-02** | § 16b *AufenthG* remains the legal basis for international student residence permits in Germany. | Requires updating `VISA_RULES` and Milestone 4 checklist text. |
| **ASM-03** | Pakistani applicants continue to have **no APS office** in Pakistan (`BR-001`). | If Germany ever introduces APS Pakistan, `BR-001` and Milestone 1 DAG must be updated via Admin release. |
| **ASM-04** | Four team members split roles across Frontend, Backend, Data/Pipeline, and QA/Docs during university semester timelines. | Release 2 (RAG AI) remains strictly decoupled so Release 1 MVP can ship independently. |

---

## 5. Proposed Performance Targets (Unbenchmarked — Require QA Sign-Off)

The following targets in SRS v2.0 Section 5 are **proposed engineering targets**, not measured production benchmarks:
- `NFR-PERF-001`: FCP ≤ 2.0 s broadband / ≤ 3.0 s 4G mobile.
- `NFR-PERF-002`: Core REST API `p95` ≤ 350 ms under 50 concurrent virtual users.
- `NFR-PERF-003`: ≥ 50 concurrent users (Release 1 MVP), scaling to ≥ 250 (Release 2).
- `NFR-PERF-004`: RAG query `p95` ≤ 4.0 s (Release 2).
- `NFR-REL-001`: 99.0% monthly uptime during semester.
