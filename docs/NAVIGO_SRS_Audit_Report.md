# NAVIGO SRS v2.0 — Independent Requirements Engineering Audit Report

| Metadata | Value |
| :--- | :--- |
| **Audit Target** | `NAVIGO_SRS_v2.0.md`, `NAVIGO_Requirements_Traceability_Matrix.xlsx`, `docs/diagrams_v2/` |
| **Audit Date** | November 30, 2026 |
| **Auditor Role** | Independent Senior Software Architect & Requirements Engineering Auditor |
| **Resulting Baseline** | `NAVIGO_SRS_v2.1.md` / `NAVIGO_SRS_v2.1.docx` |

---

## 1. Executive Audit Summary
An independent, adversarial audit of **NAVIGO SRS v2.0**, its Requirements Traceability Matrix (RTM), and its 12 accompanying diagrams identified **14 defects**: **1 Critical**, **6 High**, **5 Medium**, and **2 Low**. While SRS v2.0 succeeded in separating MVP scope from Release 2 AI/RAG and introducing standalone Business Rules, it still contained broken RTM traceability, a domain error in A-Levels attestation routing, missing RBAC/GDPR functional requirements, missing data entities (`USER_SHORTLISTS`, `AUTH_TOKENS`), a document vault filename collision bug, and diagram-to-specification mismatches.

All resolvable defects have been corrected in **SRS v2.1**, and unresolved architectural choices have been escalated to `NAVIGO_Open_Decisions_and_Assumptions`.

---

## 2. Detailed Audit Findings

| Finding ID | Severity | Category | Location | Evidence & Defect Description | Resolution in v2.1 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **AUD-01** | **Critical** | Missing Functionality / Untestable NFR | `SRS §5 (NFR-SEC-004)`, `Appendix A` | Self-service GDPR data export & account deletion was stated only as an NFR (`NFR-SEC-004`) with no Functional Requirement (`FR`) and no REST API endpoint in Appendix A. | **Resolved:** Added `FR-AUTH-006` (Self-Service Data Export & Account Deletion) and `GET /api/v1/profile/export`, `DELETE /api/v1/profile` to Appendix A. |
| **AUD-02** | **High** | Broken Traceability | `NAVIGO_Requirements_Traceability_Matrix.xlsx` | 7 of 12 NFRs (`NFR-PERF-003`, `004`, `NFR-SEC-003`, `004`, `NFR-USE-001`, `NFR-REL-001`, `NFR-MAINT-001`) were completely missing from `RTM_Rules_And_NFRs`. | **Resolved:** Regenerated RTM with 100% coverage of all FRs, BRs, and NFRs. |
| **AUD-03** | **High** | Domain / Conditional Workflow Error | `BR-004`, `FR-DOC-002`, `fig6` | Grouped `HSSC / A-Levels` together under `BISE → IBCC`. In Pakistan, Cambridge/Edexcel **A-Levels / O-Levels** students do **not** go through BISE; they obtain an **IBCC Equivalence Certificate** directly before MOFA. | **Resolved:** Split `BR-004`, `FR-DOC-002`, and `fig6` into distinct **HSSC (`BISE → IBCC`)** and **O/A-Levels (`Cambridge/Edexcel → IBCC Equivalence`)** branches, plus conditional *Studienkolleg* and Certified Copy/Sworn Translation notes. |
| **AUD-04** | **High** | Missing Security / Functional Requirement | `SRS §4.1 (AUTH)` | RBAC (`STUDENT` vs. `ADMIN` enforcement, carried from v1.0 `FR-1.3`) had no atomic Functional Requirement defining `HTTP 403 Forbidden` enforcement on admin endpoints. | **Resolved:** Added `FR-AUTH-005` (Role-Based Access Control Enforcement). |
| **AUD-05** | **High** | Missing Data Entities | `SRS §7`, `fig3_er_diagram.png` | `FR-UNI-002` (shortlisting) and `FR-AUTH-002` (10-min OTP + last 3 password hashes) had no supporting entities in Section 7 or `fig3`. | **Resolved:** Added `USER_SHORTLISTS` and `AUTH_TOKENS` (expanding Logical Data Model to 22 entities). |
| **AUD-06** | **High** | Diagram-to-Spec Disagreement | `fig5`, `FR-UNI-002`, `UC-02` | `fig5` showed **"Compare Shortlisted"** and `UC-02` shortlisted **programmes**, whereas `FR-UNI-002` only covered shortlisting **universities** with no comparison feature. | **Resolved:** Updated `FR-UNI-002` to cover both university and programme shortlisting plus side-by-side comparison. |
| **AUD-07** | **High** | Unjustified MVP Complexity | `SRS §2.3`, `NFR-SEC-002` | Mandated PostgreSQL Row-Level Security (RLS) without specifying `SET LOCAL` pooling middleware or justifying RLS over simpler application-layer `user_id` scoping for a 4-member student team. | **Escalated (`DEC-06`):** Added `DEC-06` in Open Decisions comparing RLS vs. Application-Layer Tenant Isolation for team sign-off. |
| **AUD-08** | **Medium** | Functional Bug (Filename Collision) | `FR-VLT-001` | Pattern `LastName_FirstName_<Category>.<ext>` collides when a student uploads multiple documents in the same category (e.g., 2 transcripts or 2 certificates). | **Resolved:** Updated naming pattern to `LastName_FirstName_<Category>_<seq>.<ext>`. |
| **AUD-09** | **Medium** | Brittle Quantitative Requirement | `FR-PROG-001` | Stated `2,141+ courses across 237+ disciplines` as a hard requirement rather than a point-in-time DAAD snapshot, risking false QA failure if DAAD updates its catalogue. | **Resolved:** Reframed `2,141 courses / 237 disciplines` as the *initial curated baseline snapshot (Nov 2026)*. |
| **AUD-10** | **Medium** | Missing Acceptance Criteria | `FR-AUTH-002` | Specified prohibiting reuse of the last 3 passwords, but Acceptance Criteria omitted testing password-history rejection. | **Resolved:** Added explicit 3-password reuse rejection check to `FR-AUTH-002` Acceptance Criteria. |
| **AUD-11** | **Medium** | Diagram Count Discrepancy | `fig3_er_diagram.png` | Diagram title claimed `(25 Entities)` while only 20 entities were drawn. | **Resolved:** Updated `fig3` to 22 entities and corrected title to `(22 Core Entities)`. |
| **AUD-12** | **Medium** | Sequence Diagram Mismatch | `fig8_auth_sequence.png` | Showed `POST /register` inserting `users + profile` before onboarding, whereas `USER_PROFILES` is populated during `/onboard`. | **Resolved:** Updated `fig8` to `INSERT users + auth_tokens` during registration. |
| **AUD-13** | **Low** | Hardcoded Figures in Acceptance Criteria | `FR-DOC-001` | Acceptance Criteria hardcoded `Rs. 3,000/doc` and `PKR 1,200/doc`, conflicting with `BR-011` (versioned `REGULATORY_VALUES`). | **Resolved:** Updated Acceptance Criteria to verify rendering from active `REGULATORY_VALUES` records. |
| **AUD-14** | **Low** | Release Boundary Clarity in Diagram | `fig1_system_context.png` | Did not visually distinguish Release 1 MVP components from Release 2 RAG/scheduled scraping. | **Resolved:** Added `(Release 1 MVP)` and `(Release 2)` labels to `fig1_system_context.png`. |
