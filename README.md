<div align="center">

<img src="assets/banner.svg" alt="NAVIGO — From Plans to Possibilities" width="100%"/>

<br/>

<img src="assets/logo.jpeg" alt="NAVIGO logo" width="150"/>

### 🎓 Your self-service roadmap from Pakistan to German universities

**NAVIGO** is a *Global Mobility Intelligence Platform* that turns the confusing study-abroad process into a clear, verified, step-by-step journey: universities, scholarships, document attestation, embassy rules, calculators and a personal checklist, all in one place.

<br/>

![Status](https://img.shields.io/badge/status-SRS%20v1.0%20baselined-2563eb?style=for-the-badge)
![Release](https://img.shields.io/badge/release-1%20(MVP)-0ea5e9?style=for-the-badge)
![Standard](https://img.shields.io/badge/IEEE-830--1998-6366f1?style=for-the-badge)
![Model](https://img.shields.io/badge/model-100%25%20self--service-10b981?style=for-the-badge)

![Next.js](https://img.shields.io/badge/Next.js-14+-000000?style=flat-square&logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white)
![S3](https://img.shields.io/badge/S3-AES--256-569A31?style=flat-square&logo=amazons3&logoColor=white)
![pgvector](https://img.shields.io/badge/pgvector-RAG-336791?style=flat-square&logo=postgresql&logoColor=white)

[Overview](#-overview) •
[Features](#-features) •
[Architecture](#-architecture) •
[Tech Stack](#-tech-stack) •
[Modules](#-the-11-product-modules) •
[API](#-api-at-a-glance) •
[Roadmap](#-roadmap) •
[Team](#-team)

</div>

---

## 📖 Overview

Pakistani students applying to Germany face a maze: **BISE → IBCC → MOFA** for school certificates, **HEC → MOFA** for degrees, different embassies depending on province, blocked-account (*Sperrkonto*) rules, scholarship proof requirements, and rules that change every year.

NAVIGO replaces scattered websites and expensive agents with **structured, verified, source-transparent** guidance.

| ✅ NAVIGO **is** | ❌ NAVIGO is **not** |
|---|---|
| A centralized intelligence platform with verified university, scholarship, attestation, consular and financial data | A generic LLM chatbot |
| A personalized, dependency-aware journey tracker | A visa agency or legal consultancy |
| A student-owned, encrypted document vault | An official government / embassy / university portal |
| Citation-grounded in every answer *(Release 2)* | A guarantee of admission, scholarship or visa approval |

> [!IMPORTANT]
> NAVIGO is an independent self-service informational tool, **not** an official government or embassy portal. Always confirm final requirements with the official source linked on each page.

---

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### 🧑‍🎓 Student Onboarding
Registration, email OTP verification, academic profile capture and **automatic German mission mapping** by province (Islamabad Embassy / Karachi Consulate General).

### 🏛️ University & Programme Discovery
Search and filter the **Top 50 German universities** and **2,141+ courses** across Bachelor's and Master's levels, with tuition, deadlines and application routes (direct vs *uni-assist*).

### 💰 Scholarship Discovery
German and Pakistani scholarships with clear **visa financial-proof compliance badges** (HEC / DAAD qualify, university-only awards do not).

### 📄 Conditional Document Intelligence
Dependency-aware procedures for **BISE, IBCC, HEC, MOFA, NADRA** and conditional Police Character Certificates. MOFA is hard-blocked until IBCC/HEC is done.

</td>
<td width="50%" valign="top">

### 🛂 Embassy & Visa Rules Engine
Jurisdiction-specific mission profiles (Islamabad, Karachi, Lahore, Quetta), Consular Services Portal rules and **versioned** statutory thresholds.

### 🧮 Self-Service Calculators
- **Modified Bavarian Grade Converter** (clamped to 1.0 – 4.0 with *Sehr gut → Ausreichend* classification)
- **Blocked Account (*Sperrkonto*) Calculator** using versioned regulatory values

### 🗺️ Personalized Journey
A conditional **4-milestone** checklist with enforced dependencies so you never attempt a step too early.

### 🔐 Encrypted Document Vault
AES-256 encrypted S3 storage, standardized file naming, SHA-256 hashing and readiness tracking. Your files are never sent to any AI service.

### 🤖 Citation-Grounded AI Assistant *(Release 2)*
RAG Q&A answering **only** from verified NAVIGO data, with clickable source badges and uncertainty warnings.

</td>
</tr>
</table>

---

## 🏗️ Architecture

```mermaid
flowchart LR
    S(["🧑‍🎓 Pakistani Student<br/>Bachelor's / Master's"])
    A(["🛠️ Data Administrator"])

    subgraph NAVIGO["NAVIGO Platform"]
        direction LR
        FE["⚛️ Next.js Frontend<br/>(Release 1)"]
        BE["⚡ FastAPI Backend<br/>/api/v1"]
        DB[("🐘 PostgreSQL 16+<br/>Row-Level Security")]
        VAULT[("🔐 S3 Vault<br/>AES-256")]
        BOTS["🕷️ 4-Bot Scraper<br/>+ Excel Staging"]
        RAG["🤖 RAG Assistant<br/>(Release 2)"]
        VEC[("🧠 Vector DB<br/>pgvector")]
    end

    EXT["🌐 DAAD API · German Missions<br/>HEC / IBCC / MOFA · 50 University Portals"]

    S -- "HTTPS / JWT" --> FE
    A -- "Audit & Review" --> FE
    FE -- "REST JSON" --> BE
    BE -- "SQL" --> DB
    BE -- "Presigned URLs" --> VAULT
    BE -. "Semantic query" .-> RAG
    RAG -. "Top-k chunks" .-> VEC
    BOTS -- "Curated load" --> DB
    BOTS -. "Incremental sync (R2)" .-> VEC
    EXT -. "Polite HTTP" .-> BOTS

    classDef rel2 stroke-dasharray: 5 5;
    class RAG,VEC rel2;
```

<details>
<summary><b>🔎 Design principles (click to expand)</b></summary>

<br/>

- **Deterministic first.** Release 1 runs entirely on a curated, validated relational database. No AI guesswork.
- **Retrieval ≠ Verification.** Scraped data stays *Unverified / Verification Required* until an admin or schema rule validates it.
- **Versioned regulatory values.** Fees and thresholds (e.g. *Sperrkonto*, visa fee) live in the database with `effective_from`, `source_url` and `verification_status`, never hardcoded.
- **Privacy by design.** Passport numbers, CNICs and vault files never reach any external LLM or vector index.
- **Honest integrations.** Sources with only public HTML pages are monitored, not falsely presented as live APIs.

</details>

---

## 🧰 Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Next.js 14+ (App Router) · TypeScript · Tailwind CSS · responsive (mobile / tablet / desktop) |
| **Backend** | Python 3.11+ · FastAPI · Uvicorn (ASGI) · SQLAlchemy 2.0 · Alembic |
| **Database** | PostgreSQL 16+ with **Row-Level Security** for per-student isolation |
| **File Storage** | S3-compatible (AWS S3 / Cloudflare R2 / MinIO for local dev) · AES-256 · presigned URLs |
| **Auth & Security** | Argon2id · JWT in HTTP-only Secure cookies · RBAC · rate limiting · OWASP-aligned validation |
| **Data Pipeline** | `requests` · `beautifulsoup4` · `pandas` · `openpyxl` · `PyYAML` · SHA-256 change tracking |
| **AI Layer** *(R2)* | pgvector (or Qdrant) · external LLM API (no user PII) |
| **Testing & QA** | pytest (≥ 75% coverage) · Lighthouse · Locust / k6 · OWASP ZAP · axe-core |

---

## 🧩 The 11 Product Modules

| # | Module | Code | Highlights | Release |
|:-:|---|:-:|---|:-:|
| 1 | **Authentication & Profile** | `AUTH` | Argon2id, email OTP, brute-force lockout, RBAC, data export & account deletion | R1 |
| 2 | **University Discovery** | `UNI` | Ranked catalogue, shortlist & comparison | R1 |
| 3 | **Programme & Admission** | `PROG` | Multi-discipline search, eligibility & deadlines | R1 |
| 4 | **Scholarship Discovery** | `SCHOL` | Dual-country directory, visa-proof compliance flags | R1 |
| 5 | **Document & Authority Intelligence** | `DOC` | BISE / IBCC / HEC / MOFA / NADRA workflow engine | R1 |
| 6 | **Embassy & Visa Rules** | `VISA` | Jurisdiction-aware missions, versioned consular rules | R1 |
| 7 | **Financial Calculators** | `FIN` | Bavarian grade converter, *Sperrkonto* calculator | R1 |
| 8 | **Personalized Journey** | `JRN` | 4 milestones, dependency-enforced checklist | R1 |
| 9 | **Document Vault** | `VLT` | Encrypted upload, standardized naming, readiness tracking | R1 |
| 10 | **AI Assistant** | `AI` | Citation-grounded RAG, uncertainty disclosure | **R2** |
| 11 | **Data Management & Verification** | `DM` | Curated YAML baseline, scraper bots, Excel staging, SHA-256 change detection | R1 / R2 |

### 🛤️ Conditional attestation paths

```mermaid
flowchart TD
    Q{"Qualification?"}
    Q -->|"Matric / Inter (HSSC)"| B["BISE"] --> I["IBCC"] --> M["MOFA Apostille"]
    Q -->|"O / A-Levels"| E["IBCC Equivalence"] --> M
    Q -->|"Bachelor's / Master's"| H["HEC e-Services"] --> M
    M --> V["🛂 Consular Services Portal"]
    P["Police Certificate"] -. "only if requested" .-> V
```

> MOFA attestation is **hard-blocked** until the prior IBCC or HEC step is complete (`HARD_BLOCKING` dependency in a DAG).

### 🧭 Journey at a glance

```mermaid
flowchart LR
    M1["① Identity & Academic<br/>Attestation"] --> M2["② University Applications<br/>& Admission"]
    M2 --> M3["③ Financial Proof<br/>& Consular Visa"]
    M3 --> M4["④ Arrival & Residence<br/>Legalization"]
    style M1 fill:#dbeafe,stroke:#2563eb,color:#0b1f4d
    style M2 fill:#bfdbfe,stroke:#2563eb,color:#0b1f4d
    style M3 fill:#93c5fd,stroke:#2563eb,color:#0b1f4d
    style M4 fill:#60a5fa,stroke:#1d4ed8,color:#0b1f4d
```

> Milestones are generated conditionally from each student's qualification, target degree and province. For example, a Master's student from Lahore gets HEC → MOFA items and Islamabad Embassy visa steps, and never APS items.

---

## 🗄️ Data Model

NAVIGO is backed by **22 core entities** covering users, universities, courses, scholarships, missions, visa rules, authorities, document procedures, journeys, vault documents, versioned regulatory values and the scraper audit trail.

<div align="center">
<img src="assets/erd.png" alt="NAVIGO Entity-Relationship Diagram" width="95%"/>
<br/>
<sub>Entity-Relationship Diagram (22 core entities)</sub>
</div>

---

## 🔌 API at a Glance

Versioned REST over HTTPS, auto-documented through OpenAPI 3.0 (FastAPI).

<details>
<summary><b>View core endpoints</b></summary>

<br/>

| Area | Endpoints |
|---|---|
| **Health** | `GET /api/v1/health` |
| **Auth** | `POST /auth/register` · `/verify-otp` · `/login` · `/logout` · `/reset-password` |
| **Profile** | `GET/PUT /profile` · `POST /profile/onboard` · `GET /profile/export` · `DELETE /profile` |
| **Discovery** | `GET /universities` · `GET /courses` · `GET /scholarships` |
| **Missions & Rules** | `GET /missions` · `GET /visa-rules` · `GET /pakistan-authorities` |
| **Calculators** | `POST /tools/bavarian-grade` · `POST /tools/sperrkonto` |
| **Journey** | `GET /journey` · `PUT /checklist/{item_id}` |
| **Vault** | `GET/POST/PUT/DELETE /vault/documents` |
| **AI** *(R2)* | `POST /rag/query` |
| **Admin** | `GET/PUT /admin/regulatory-values` · `POST /admin/pipeline/run` |

All paths are prefixed with `/api/v1`.

</details>

---

## 🔒 Security & Privacy

- 🔑 **Argon2id** password hashing, with OTP expiry (10 min) and a 3-request/hour limit
- 🍪 **HTTP-only, Secure, SameSite=Lax** JWT session cookies, with a 15-minute lockout after 5 failed logins
- 🧱 **PostgreSQL Row-Level Security** for strict tenant isolation
- 🗝️ **AES-256 at rest**, TLS 1.2/1.3 in transit, presigned URLs only
- 🛡️ Parameterized queries, magic-byte upload validation (≤ 10 MB), auth rate limiting
- 🗑️ **GDPR-aligned** self-service data export and permanent account deletion
- 🚫 **Zero PII to external AI** (vault files, passports and CNICs are never indexed or sent out)

---

## 🎯 Quality Targets

| Metric | Target |
|---|---|
| First Contentful Paint | ≤ 2.0 s broadband · ≤ 3.0 s simulated 4G |
| API latency (p95) | ≤ 350 ms at 50 concurrent users |
| Concurrency | ≥ 50 sessions (R1) → ≥ 250 (R2) |
| RAG latency (p95) | ≤ 4.0 s *(R2)* |
| Availability | 99.0% monthly during semester, daily backups (14-day retention) |
| Backend test coverage | ≥ 75% |
| Accessibility | WCAG 2.1 A/AA |

> Performance figures are **proposed targets** to be validated during QA.

---

## 🚀 Roadmap

```mermaid
flowchart LR
    R1["🚀 Release 1 · MVP<br/>Deterministic core platform"] --> R2["🤖 Release 2 · Intelligent Layer<br/>RAG assistant + automated scrapers"] --> R3["🌍 Release 3 · Expansion<br/>New corridors, PWA, analytics"]
    style R1 fill:#dbeafe,stroke:#2563eb,color:#0b1f4d
    style R2 fill:#bfdbfe,stroke:#2563eb,color:#0b1f4d
    style R3 fill:#93c5fd,stroke:#1d4ed8,color:#0b1f4d
```

| Stage | Scope | Goal |
|---|---|---|
| **Release 1: MVP** | AUTH · UNI · PROG · SCHOL · DOC · VISA · FIN · JRN · VLT · DM | A reliable, 100% deterministic self-service platform for Pakistan → Germany |
| **Release 2: Intelligent Layer** | Citation-grounded RAG assistant · cron-scheduled scrapers · incremental vector sync | Evidence-based conversational help and automated freshness monitoring |
| **Release 3: Expansion** | New destination corridors · PWA / mobile · deadline digests · analytics | Scale beyond Germany |

---

## 📚 Documentation

| Document | Description |
|---|---|
| 📘 [**Software Requirements Specification**](docs/NAVIGO_SRS.docx) | Full IEEE 830-1998 SRS v1.0: business rules, 11 modules, NFRs, data model, use cases, risk register, acceptance gates and official references |

---

## ⚙️ Getting Started

> [!NOTE]
> The repository currently holds the project specification. Setup instructions below describe the planned Release 1 development workflow and will be finalized as the code lands.

```bash
# 1. Clone
git clone https://github.com/<your-username>/NAVIGO.git
cd NAVIGO

# 2. Backend (planned)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# 3. Frontend (planned)
cd ../frontend
npm install
npm run dev
```

---

## 👥 Team

Built by a four-member team at the **Institute of Data Science, UET Lahore**.

| Name | Registration No. |
|---|---|
| **Ubaid Ur Rahman** | 2025-DS-97 |
| **Azlan Khurshid** | 2025-DS-59 |
| **Sohaib Shahid** | 2025-DS-92 |
| **Muhammad Abdullah** | 2025-DS-111 |

**Submitted to:** Miss Hijab Zehra

---

## ⚖️ Disclaimer

NAVIGO is an independent, self-service informational tool. It does **not** issue or legalize documents, submit applications, book embassy appointments, provide legal or immigration representation, or guarantee admission, scholarship or visa outcomes. Processing times shown are estimates, not official commitments.

---

<div align="center">

**NAVIGO: From Plans to Possibilities** ✈️

⭐ If you find this project interesting, consider giving it a star!

</div>
