"""Pipeline orchestrator: coordinates scraper bots, Excel export, change diffing, and RAG sync."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml

from navigo_pipeline.models import RagDocument, utc_now_iso
from navigo_pipeline.scrapers.base import BaseScraper
from navigo_pipeline.scrapers.pakistan_docs_bot import PakistanDocsScraperBot
from navigo_pipeline.scrapers.scholarship_bot import ScholarshipScraperBot
from navigo_pipeline.scrapers.university_bot import UniversityScraperBot
from navigo_pipeline.scrapers.visa_rules_bot import VisaRulesScraperBot
from navigo_pipeline.storage.change_tracker import ChangeTracker
from navigo_pipeline.storage.excel_exporter import ExcelExporter
from navigo_pipeline.storage.rag_sync import RagSynchronizer, SqliteVectorStore
from navigo_pipeline.utils.hashing import compute_content_hash
from navigo_pipeline.utils.http_client import PoliteHttpClient


BOT_REGISTRY: dict[str, type[BaseScraper]] = {
    "university_bot": UniversityScraperBot,
    "scholarship_bot": ScholarshipScraperBot,
    "visa_rules_bot": VisaRulesScraperBot,
    "pakistan_docs_bot": PakistanDocsScraperBot,
}


def load_config(config_path: str | Path = "config/sources.yaml") -> dict[str, Any]:
    """Load YAML pipeline configuration."""
    with Path(config_path).open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def run_pipeline(
    config_path: str | Path = "config/sources.yaml",
    bot_names: list[str] | None = None,
    base_dir: str | Path = ".",
) -> dict[str, Any]:
    """Run selected scraper bots, export Excel workbooks, and apply incremental RAG updates."""
    root = Path(base_dir)
    cfg = load_config(root / config_path if not Path(config_path).is_absolute() else config_path)
    pipe_cfg = cfg.get("pipeline", {})

    http = PoliteHttpClient(
        user_agent=pipe_cfg.get("user_agent", "NavigoResearchBot/1.0"),
        timeout_seconds=int(pipe_cfg.get("request_timeout_seconds", 20)),
        min_delay_seconds=float(pipe_cfg.get("min_delay_seconds", 1.5)),
        max_retries=int(pipe_cfg.get("max_retries", 2)),
        respect_robots_txt=bool(pipe_cfg.get("respect_robots_txt", True)),
    )

    tracker = ChangeTracker(root / pipe_cfg.get("state_db_path", "data/state/navigo_tracker.db"))
    exporter = ExcelExporter(root / pipe_cfg.get("output_excel_dir", "data/excel"))
    rag_sync = RagSynchronizer(
        vector_store=SqliteVectorStore(root / pipe_cfg.get("rag_local_store_path", "data/rag_vectors.db"))
    )

    selected = bot_names or list(BOT_REGISTRY.keys())
    all_sheets: dict[str, list[dict[str, Any]]] = {}
    all_change_events: list[dict[str, str]] = []
    all_errors: list[str] = []
    rag_stats: dict[str, Any] = {}

    for name in selected:
        bot_cls = BOT_REGISTRY.get(name)
        if not bot_cls:
            raise ValueError(f"Unknown bot '{name}'. Available: {list(BOT_REGISTRY.keys())}")

        print(f"[orchestrator] Starting {name}...", flush=True)
        bot_cfg = cfg.get("bots", {}).get(name, {})
        bot = bot_cls(http_client=http, config=bot_cfg)
        output = bot.run()
        print(
            f"[orchestrator] Finished {name}: sheets={ {k: len(v) for k, v in output.sheet_records.items()} }, "
            f"rag_docs={len(output.rag_documents)}, errors={len(output.errors)}",
            flush=True,
        )
        all_errors.extend(output.errors)

        for sheet_name, rows in output.sheet_records.items():
            all_sheets.setdefault(sheet_name, []).extend(rows)

        # Only detect removals when the bot scraped without fatal source errors.
        diff = tracker.diff_and_commit(name, output.rag_documents, detect_removals=not output.errors)
        all_change_events.extend(diff.change_events)
        rag_stats[name] = rag_sync.sync_diff(diff)

    # Merge curated verified baseline (Missions in Pakistan, Visa Rules, HEC/IBCC/MOFA/NADRA)
    curated_path = root / "config" / "curated_pakistan_missions_and_docs.yaml"
    if curated_path.exists():
        curated_rag_docs = _merge_curated_pakistan_baseline(curated_path, all_sheets)
        if curated_rag_docs:
            c_diff = tracker.diff_and_commit("curated_baseline", curated_rag_docs, detect_removals=True)
            all_change_events.extend(c_diff.change_events)
            rag_stats["curated_baseline"] = rag_sync.sync_diff(c_diff)

    all_sheets["Change_Log"] = all_change_events
    exported_files = [str(p) for p in exporter.export_master_workbook(all_sheets)]

    tracker.close()
    if hasattr(rag_sync.vector_store, "close"):
        rag_sync.vector_store.close()

    return {
        "bots_run": selected,
        "exported_files": exported_files,
        "rag_sync_stats": rag_stats,
        "changes_detected": len(all_change_events),
        "errors": all_errors,
    }


def _merge_curated_pakistan_baseline(
    curated_path: Path,
    all_sheets: dict[str, list[dict[str, Any]]],
) -> list[RagDocument]:
    """Load curated Mission/Visa/Pakistan Authority records into Excel sheets and RAG documents."""
    with curated_path.open("r", encoding="utf-8") as fh:
        curated = yaml.safe_load(fh) or {}

    now = utc_now_iso()
    rag_docs: list[RagDocument] = []

    missions = curated.get("missions_pakistan") or []
    if missions:
        all_sheets["Missions_Pakistan"] = [{**m, "last_verified_at": now} for m in missions]
        for m in missions:
            text = "\n".join(f"{k}: {v}" for k, v in m.items())
            meta = {"office_id": m["office_id"], "city": m["city"], "jurisdiction": m["jurisdiction"], "country": "Pakistan"}
            rag_docs.append(
                RagDocument(
                    doc_id=f"curated_mission::{m['office_id']}",
                    bot_name="curated_baseline",
                    domain="missions_pakistan",
                    title=m["office_name"],
                    content=text,
                    source_url=m["official_url"],
                    metadata=meta,
                    content_hash=compute_content_hash(text, meta),
                )
            )

    c_visa = curated.get("curated_visa_rules") or []
    if c_visa:
        existing_visa = all_sheets.get("Visa_Rules", [])
        all_sheets["Visa_Rules"] = [{**v, "last_verified_at": now} for v in c_visa] + existing_visa
        for v in c_visa:
            text = "\n".join(f"{k}: {val}" for k, val in v.items())
            meta = {"rule_id": v["rule_id"], "jurisdiction": v["jurisdiction"], "verified_baseline": True}
            rag_docs.append(
                RagDocument(
                    doc_id=f"curated_visa::{v['rule_id']}",
                    bot_name="curated_baseline",
                    domain="visa_rules",
                    title=v["topic"],
                    content=text,
                    source_url=v["official_url"],
                    metadata=meta,
                    content_hash=compute_content_hash(text, meta),
                )
            )

    c_docs = curated.get("curated_pakistan_docs") or []
    if c_docs:
        existing_docs = all_sheets.get("Pakistan_Documents", [])
        all_sheets["Pakistan_Documents"] = [{**d, "last_verified_at": now} for d in c_docs] + existing_docs
        for d in c_docs:
            text = "\n".join(f"{k}: {val}" for k, val in d.items())
            meta = {"doc_id": d["doc_id"], "institution": d["institution_name"], "verified_baseline": True}
            rag_docs.append(
                RagDocument(
                    doc_id=f"curated_pk_doc::{d['doc_id']}",
                    bot_name="curated_baseline",
                    domain="pakistan_docs",
                    title=d["document_name"],
                    content=text,
                    source_url=d["source_url"],
                    metadata=meta,
                    content_hash=compute_content_hash(text, meta),
                )
            )

    return rag_docs


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Navigo scraper team & RAG incremental sync.")
    parser.add_argument(
        "--bots",
        nargs="*",
        choices=list(BOT_REGISTRY.keys()),
        help="Optional subset of bots to run (default: all bots).",
    )
    parser.add_argument("--config", default="config/sources.yaml", help="Path to YAML source config.")
    args = parser.parse_args()

    summary = run_pipeline(config_path=args.config, bot_names=args.bots)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
