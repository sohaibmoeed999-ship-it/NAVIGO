"""SQLite change-detection engine for tracking document diffs across scraper runs."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from navigo_pipeline.models import RagDocument, utc_now_iso


@dataclass
class DiffBatch:
    """Result of comparing newly scraped documents against persisted state."""

    added: list[RagDocument]
    modified: list[RagDocument]
    unchanged: list[RagDocument]
    removed_ids: list[str]
    change_events: list[dict[str, str]]


class ChangeTracker:
    """Persists content hashes per doc_id so only changed rules trigger Excel logs and RAG updates."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: sqlite3.Connection | None = None
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
        return self._conn

    def close(self) -> None:
        """Explicitly close the SQLite connection (releases WAL lock on Windows)."""
        if self._conn:
            self._conn.close()
            self._conn = None

    def _init_schema(self) -> None:
        conn = self._connect()
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS document_state (
                doc_id TEXT PRIMARY KEY,
                bot_name TEXT NOT NULL,
                domain TEXT NOT NULL,
                title TEXT NOT NULL,
                source_url TEXT NOT NULL,
                content_hash TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                last_scraped_at TEXT NOT NULL,
                last_changed_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS change_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id TEXT NOT NULL,
                bot_name TEXT NOT NULL,
                event_type TEXT NOT NULL,
                source_url TEXT NOT NULL,
                old_hash TEXT,
                new_hash TEXT,
                detected_at TEXT NOT NULL
            )
            """
        )
        conn.commit()

    def diff_and_commit(self, bot_name: str, docs: list[RagDocument], detect_removals: bool = True) -> DiffBatch:
        """Compare incoming documents for a bot against SQLite state and persist new hashes."""
        now = utc_now_iso()
        added: list[RagDocument] = []
        modified: list[RagDocument] = []
        unchanged: list[RagDocument] = []
        removed_ids: list[str] = []
        change_events: list[dict[str, str]] = []

        conn = self._connect()
        rows = conn.execute(
            "SELECT doc_id, content_hash, source_url FROM document_state WHERE bot_name = ? AND status = 'active'",
            (bot_name,),
        ).fetchall()
        existing = {row[0]: (row[1], row[2]) for row in rows}
        seen_ids: set[str] = set()

        for doc in docs:
            seen_ids.add(doc.doc_id)
            prev = existing.get(doc.doc_id)
            if prev is None:
                added.append(doc)
                event_type = "added"
                old_hash = ""
            elif prev[0] != doc.content_hash:
                modified.append(doc)
                event_type = "modified"
                old_hash = prev[0]
            else:
                unchanged.append(doc)
                conn.execute(
                    "UPDATE document_state SET last_scraped_at = ? WHERE doc_id = ?",
                    (now, doc.doc_id),
                )
                continue

            conn.execute(
                """
                INSERT INTO document_state
                    (doc_id, bot_name, domain, title, source_url, content_hash, metadata_json, last_scraped_at, last_changed_at, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')
                ON CONFLICT(doc_id) DO UPDATE SET
                    bot_name = excluded.bot_name,
                    domain = excluded.domain,
                    title = excluded.title,
                    source_url = excluded.source_url,
                    content_hash = excluded.content_hash,
                    metadata_json = excluded.metadata_json,
                    last_scraped_at = excluded.last_scraped_at,
                    last_changed_at = excluded.last_changed_at,
                    status = 'active'
                """,
                (
                    doc.doc_id,
                    doc.bot_name,
                    doc.domain,
                    doc.title,
                    doc.source_url,
                    doc.content_hash,
                    json.dumps(doc.metadata, ensure_ascii=False),
                    now,
                    now,
                ),
            )
            conn.execute(
                """
                INSERT INTO change_log (doc_id, bot_name, event_type, source_url, old_hash, new_hash, detected_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (doc.doc_id, bot_name, event_type, doc.source_url, old_hash, doc.content_hash, now),
            )
            change_events.append(
                {
                    "doc_id": doc.doc_id,
                    "bot_name": bot_name,
                    "event_type": event_type,
                    "source_url": doc.source_url,
                    "detected_at": now,
                }
            )

        if detect_removals:
            for doc_id, (old_hash, src_url) in existing.items():
                if doc_id not in seen_ids:
                    removed_ids.append(doc_id)
                    conn.execute(
                        "UPDATE document_state SET status = 'removed', last_changed_at = ? WHERE doc_id = ?",
                        (now, doc_id),
                    )
                    conn.execute(
                        """
                        INSERT INTO change_log (doc_id, bot_name, event_type, source_url, old_hash, new_hash, detected_at)
                        VALUES (?, ?, 'removed', ?, ?, '', ?)
                        """,
                        (doc_id, bot_name, src_url, old_hash, now),
                    )
                    change_events.append(
                        {
                            "doc_id": doc_id,
                            "bot_name": bot_name,
                            "event_type": "removed",
                            "source_url": src_url,
                            "detected_at": now,
                        }
                    )

        conn.commit()

        return DiffBatch(
            added=added,
            modified=modified,
            unchanged=unchanged,
            removed_ids=removed_ids,
            change_events=change_events,
        )
