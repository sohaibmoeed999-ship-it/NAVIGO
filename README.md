# Navigo — Pakistan → Germany Study Visa Data & RAG Sync Pipeline

Automated multi-bot scraping, Excel staging, hash-based change detection, and incremental RAG Vector DB synchronization for **Pakistani Bachelor's & Master's students applying to Germany**.

---

## Architecture Overview

1. **Scraper Team (`navigo_pipeline/scrapers/`)**
   - `university_bot.py` — Collects top 50 German universities (English & German taught Bachelor's/Master's) from DAAD, Hochschulkompass, `uni-assist.de`, and factual university indexes (citing official `.de` university pages).
   - `scholarship_bot.py` — Monitors German Government/public scholarships (`DAAD`, `DAAD Pakistan`, `Deutschlandstipendium`) and Pakistan `HEC` scholarships.
   - `visa_rules_bot.py` — Monitors `pakistan.diplo.de` (Islamabad/Karachi), `digital.diplo.de` (Consular Services Portal), `uni-assist.de` Pakistan rules, and blocked account thresholds.
   - `pakistan_docs_bot.py` — Monitors Pakistan-side institutions: `HEC e-Services` (degree attestation), `IBCC` (Matric/Inter/O-A Levels), `MOFA Apostille`, and Police Character Certificate portals.

2. **Excel-First Staging (`navigo_pipeline/storage/excel_exporter.py`)**
   - Exports all scraped structured tables (`Universities`, `Courses`, `Scholarships`, `Visa_Rules`, `Pakistan_Documents`, `Change_Log`) into `data/excel/navigo_master_data.xlsx` for manual review before loading into the production app database.

3. **Change Detection & Incremental RAG Sync (`change_tracker.py` + `rag_sync.py`)**
   - Computes normalized **SHA-256** content hashes per document in `data/state/navigo_tracker.db`.
   - Only `added`, `modified`, and `removed` documents trigger Vector DB updates:
     1. Stale chunks for modified/removed URLs are **deleted** first.
     2. Updated documents are re-chunked, embedded, and **upserted** into the Vector DB (`SqliteVectorStore` locally, or `QdrantVectorStore` / `pgvector` in production).
   - `scheduler.py` runs `visa_rules_bot` and `pakistan_docs_bot` **daily**, and `university_bot` and `scholarship_bot` **weekly**.

---

## Setup & Usage

```bash
# Install dependencies (including openpyxl for .xlsx output)
pip install -r requirements.txt

# Run unit tests (offline with mocked HTML fixtures)
python -m unittest discover -s tests -v

# Run all 4 scraper bots live -> generate Excel + sync RAG vectors
python -m navigo_pipeline.orchestrator

# Run only volatile embassy + Pakistan docs bots
python -m navigo_pipeline.orchestrator --bots visa_rules_bot pakistan_docs_bot

# Run recurring scheduler (or single pass with --once)
python -m navigo_pipeline.scheduler --once
```
