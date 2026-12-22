# NAVIGO SRS Revision Report (v1.0 → v2.0)

| Metadata | Value |
| :--- | :--- |
| **Document Title** | NAVIGO — SRS v1.0 to v2.0 Revision & Audit Report |
| **Date** | November 30, 2026 |
| **Baseline Reviewed** | `docs/NAVIGO_SRS_v1.0.md` |
| **Target Baseline** | `docs/NAVIGO_SRS_v2.0.md` |

---

## 1. Executive Summary
SRS v1.0 established the initial technical vision for NAVIGO but exhibited structural and scoping issues common in early specifications: bundled requirements across modules, enterprise-scale performance assumptions (500 concurrent users, 99.5% uptime) unsuited for a four-member student team's initial release, hardcoded regulatory numbers, and premature inclusion of RAG AI as an MVP prerequisite.

SRS v2.0 resolves these issues by:
- Decomposing 8 coarse modules into **11 atomic product modules** (`AUTH`, `UNI`, `PROG`, `SCHOL`, `DOC`, `VISA`, `FIN`, `JRN`, `VLT`, `AI`, `DM`).
- Extracting **16 standalone Business Rules (`BR-001`–`BR-016`)** separate from functional mechanics.
- Deferring **AI/RAG and automated scraper scheduling to Release 2**, keeping Release 1 (MVP) 100% deterministic and feasible for a 4-member team.
- Versioning all statutory fees and thresholds in `REGULATORY_VALUES`.
- Modeling **conditional document procedures** (Bachelor BISE→IBCC vs. Master HEC, conditional Police Certificate, `HARD_BLOCKING` MOFA prerequisite).
- Expanding the visual architecture from 4 diagrams to **12 diagrams**.

---

## 2. Requirement-by-Requirement Audit & Classification

Classification Legend: **KEEP** | **IMPROVE** | **REWRITE** | **REMOVE** | **DEFER** | **VERIFY**

| v1.0 Req ID | v1.0 Summary | Classification | v2.0 Target ID(s) | Rationale & Action Taken |
| :--- | :--- | :--- | :--- | :--- |
| **FR-1.1 / FR-1.2 / FR-1.3** | Registration, Argon2id, OTP, RBAC | **IMPROVE** | `FR-AUTH-001`, `002`, `003` | Split into atomic requirements with explicit preconditions, HTTP error codes, and acceptance criteria. |
| **FR-1.4** | Student onboarding & Islamabad/Karachi mapping | **IMPROVE** | `FR-AUTH-004`, `BR-002`, `BR-003` | Separated province-to-mission policy into `BR-002`/`BR-003`; retained automatic assignment. |
| **FR-2.1** | Ranked Top 50 German universities | **KEEP + VERIFY** | `FR-UNI-001`, `FR-UNI-002` | Preserved DFG/Excellence/TU9/U15/UAS7 selection basis; added shortlisting (`FR-UNI-002`) and marked 50-university baseline as curated seed. |
| **FR-2.2 / FR-2.3** | 2,141+ multi-discipline course search & details | **IMPROVE** | `FR-PROG-001`, `FR-PROG-002` | Extracted into dedicated Programme module (`PROG`) with explicit parameter filters and `ADMISSION_REQS` join. |
| **FR-3.1 / FR-3.2** | German & Pakistani scholarships + visa financial-proof flag | **KEEP** | `FR-SCHOL-001`, `FR-SCHOL-002`, `BR-007` | Extracted HEC vs. university scholarship visa rule into standalone `BR-007`. |
| **FR-4.1** | Jurisdiction-aware German Mission directory | **KEEP + VERIFY** | `FR-VISA-001`, `BR-002`, `BR-003` | Preserved Islamabad, Karachi, Lahore HC limits, and Quetta `Verification Required` flag. |
| **FR-4.2** | Visa rules (€75, €992/mo, 1 Jul 2025 remonstration) | **REWRITE** | `FR-VISA-002`, `BR-008`..`BR-011` | Removed hardcoded threshold assumptions; moved fees/dates into versioned `REGULATORY_VALUES` (`BR-011`). |
| **FR-4.3** | Pakistani authority guides (HEC, IBCC, MOFA, NADRA, PCC) | **REWRITE** | `FR-DOC-001`, `FR-DOC-002`, `BR-004`..`BR-006` | Replaced static list with conditional workflow engine (`FR-DOC-002`) distinguishing Bachelor vs. Master paths and conditional Police Certificate. |
| **FR-5.1 / FR-5.2** | Bavarian Grade & *Sperrkonto* calculators | **IMPROVE** | `FR-FIN-001`, `FR-FIN-002`, `BR-012`, `BR-013` | Added strict input validation bounds and linked *Sperrkonto* to versioned `REGULATORY_VALUES` + neutrality rule (`BR-012`). |
| **FR-6.1 / FR-6.2** | 4-milestone journey & `HARD_BLOCKING` checklist | **KEEP** | `FR-JRN-001`, `FR-JRN-002`, `BR-005` | Formalized DAG enforcement and `HTTP 409 Conflict` exception handling. |
| **FR-6.3** | Encrypted Document Vault | **IMPROVE** | `FR-VLT-001`, `FR-VLT-002`, `BR-016` | Split upload/naming from readiness lifecycle; reinforced MIME magic-byte validation and PII guardrail. |
| **FR-7.1 / FR-7.2 / FR-7.3** | Citation-grounded RAG AI Assistant | **DEFER (to Release 2)** | `FR-AI-001`, `FR-AI-002` | Deferred from MVP to Release 2 so the 4-member team delivers the verified data foundation first. |
| **FR-8.1 / FR-8.2 / FR-8.3** | 4-bot scraper team, Excel staging, incremental RAG sync | **DEFER / IMPROVE** | `FR-DM-001`, `FR-DM-002`, `FR-DM-003`, `BR-014` | Manual/curated baseline loader (`FR-DM-001`) is Release 1; automated cron scheduling & incremental vector sync (`FR-DM-003`) are Release 2. |
| **NFR-1..4** | 500 concurrent users, 99.5% uptime, FCP ≤1.5s | **REWRITE + VERIFY** | `NFR-PERF-001`..`NFR-MAINT-001` | Adjusted MVP concurrency to 50 users (250 in Release 2), uptime to 99.0%, and marked unbenchmarked metrics as `[Proposed Target]`. |
| **IR-2** | External HTTP/JSON endpoints | **REWRITE** | `IR-EXT-001` | Explicitly separated documented JSON endpoint (`www2.daad.de`) from public HTML websites and SSL-broken `.gov.pk` fallbacks. |

---

## 3. Structural & Documentation Improvements
1. **Requirements Traceability Matrix (RTM):** Added `NAVIGO_Requirements_Traceability_Matrix.xlsx` mapping every FR to Module, Use Case, Business Rule, Data Entity, Acceptance Test, Release, and Source.
2. **Open Decisions & Assumptions Register:** Added `NAVIGO_Open_Decisions_and_Assumptions.docx` to make unresolved regulatory/technical questions explicit rather than hiding assumptions.
3. **Diagram Expansion:** Expanded from 4 diagrams to 12 diagrams covering System Context, Use Cases, 20-entity ER, 4 Activity diagrams, 3 Sequence diagrams, Data Ingestion Pipeline, and Dependency Graph.
