"""Vector retrieval integrating data/rag_vectors.db and navigo_pipeline/storage/rag_sync.py."""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path
from typing import Any

from backend.app.rag.guards import chunk_requires_verification
from backend.app.rag.schemas import RetrievedChunk, VALID_DOMAINS
from navigo_pipeline.storage.rag_sync import (
    EmbeddingProvider,
    HashDemoEmbedder,
    SqliteVectorStore,
    VectorStoreAdapter,
)

DEFAULT_RAG_DB_PATH = Path(__file__).resolve().parents[3] / "data" / "rag_vectors.db"

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}", re.IGNORECASE)
_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "are",
        "with",
        "what",
        "when",
        "where",
        "which",
        "who",
        "how",
        "does",
        "can",
        "from",
        "this",
        "that",
        "have",
        "need",
        "about",
        "into",
        "your",
        "pakistan",
        "germany",
        "german",
    }
)


def _extract_keywords(text: str) -> set[str]:
    tokens = {t.lower() for t in _TOKEN_RE.findall(text)}
    return {t for t in tokens if t not in _STOPWORDS}


def _normalize_query_for_embedding(query_text: str) -> str:
    """Strip punctuation so bag-of-words embedders match tokens cleanly."""
    return " ".join(re.findall(r"[A-Za-z0-9_-]+", query_text))


class RagRetriever:
    """Retrieves top-k chunks from SqliteVectorStore (data/rag_vectors.db) or any VectorStoreAdapter."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        vector_store: VectorStoreAdapter | None = None,
        embedder: EmbeddingProvider | None = None,
    ) -> None:
        env_db = os.getenv("NAVIGO_RAG_DB_PATH")
        self.db_path = Path(db_path or env_db or DEFAULT_RAG_DB_PATH)
        self._vector_store = vector_store
        self.embedder: EmbeddingProvider = embedder or HashDemoEmbedder()

    def retrieve(
        self,
        query_text: str,
        top_k: int = 5,
        domain_filter: str | None = None,
    ) -> list[RetrievedChunk]:
        """Embed sanitized query and retrieve top_k chunks with optional domain filter."""
        if domain_filter is not None and domain_filter not in VALID_DOMAINS:
            raise ValueError(
                f"Invalid domain_filter '{domain_filter}'. Must be one of: {', '.join(VALID_DOMAINS)}"
            )

        if not query_text.strip() or top_k <= 0:
            return []

        norm_query = _normalize_query_for_embedding(query_text) or query_text
        query_embedding = self.embedder.embed([norm_query])[0]

        # Fetch extra candidates so hybrid keyword re-ranking surfaces exact matches
        candidate_k = max(top_k * 4, 20)
        raw_hits, updated_map = self._search_store(query_embedding, candidate_k, domain_filter)

        keywords = _extract_keywords(query_text)
        chunks: list[RetrievedChunk] = []
        for hit in raw_hits:
            content = str(hit.get("content", ""))
            title = str(hit.get("title", ""))
            metadata = dict(hit.get("metadata") or {})
            base_score = float(hit.get("score", 0.0))

            # Lightweight lexical overlap boost for deterministic bag-of-words retrieval
            if keywords and isinstance(self.embedder, HashDemoEmbedder):
                haystack = f"{title} {content}".lower()
                matches = sum(1 for kw in keywords if kw in haystack)
                lexical_ratio = matches / len(keywords)
                if matches == 0:
                    combined_score = round(base_score * 0.25, 4)
                else:
                    combined_score = round(min(1.0, base_score * 0.65 + lexical_ratio * 0.35), 4)
            else:
                combined_score = round(base_score, 4)

            chunk_id = str(hit.get("chunk_id", ""))
            chunk = RetrievedChunk(
                chunk_id=chunk_id,
                doc_id=str(hit.get("doc_id", "")),
                domain=str(hit.get("domain", "")),
                title=title,
                source_url=str(hit.get("source_url", "")),
                content=content,
                score=combined_score,
                metadata=metadata,
                updated_at=hit.get("updated_at") or updated_map.get(chunk_id),
                verification_status=str(metadata.get("verification_status", "Verified")),
            )
            if chunk_requires_verification(chunk):
                chunk = RetrievedChunk(
                    chunk_id=chunk.chunk_id,
                    doc_id=chunk.doc_id,
                    domain=chunk.domain,
                    title=chunk.title,
                    source_url=chunk.source_url,
                    content=chunk.content,
                    score=chunk.score,
                    metadata=chunk.metadata,
                    updated_at=chunk.updated_at,
                    verification_status="Verification Required",
                )
            chunks.append(chunk)

        chunks.sort(key=lambda c: c.score, reverse=True)
        return chunks[:top_k]

    def _search_store(
        self,
        query_embedding: list[float],
        candidate_k: int,
        domain_filter: str | None,
    ) -> tuple[list[dict[str, Any]], dict[str, str]]:
        if self._vector_store is not None:
            return self._vector_store.search(query_embedding, top_k=candidate_k, domain=domain_filter), {}

        if not self.db_path.exists():
            return [], {}

        # Open a thread-safe per-call SqliteVectorStore and close it cleanly
        store = SqliteVectorStore(self.db_path)
        try:
            hits = store.search(query_embedding, top_k=candidate_k, domain=domain_filter)
            updated_map = self._fetch_updated_at(store._conn, [h["chunk_id"] for h in hits])
            return hits, updated_map
        finally:
            store.close()

    @staticmethod
    def _fetch_updated_at(conn: sqlite3.Connection, chunk_ids: list[str]) -> dict[str, str]:
        if not chunk_ids:
            return {}
        placeholders = ",".join("?" for _ in chunk_ids)
        rows = conn.execute(
            f"SELECT chunk_id, updated_at FROM rag_chunks WHERE chunk_id IN ({placeholders})",
            chunk_ids,
        ).fetchall()
        return {str(r[0]): str(r[1]) for r in rows}
