"""Incremental RAG Vector DB synchronization triggered by scraper hash diffs."""

from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from navigo_pipeline.models import RagDocument, utc_now_iso
from navigo_pipeline.storage.change_tracker import DiffBatch
from navigo_pipeline.utils.text_cleaner import chunk_text


@dataclass
class VectorChunk:
    """Single embedded text chunk stored in a Vector DB for RAG retrieval."""

    chunk_id: str
    doc_id: str
    chunk_index: int
    domain: str
    title: str
    source_url: str
    content: str
    embedding: list[float]
    metadata: dict[str, Any]
    updated_at: str


class EmbeddingProvider(ABC):
    """Interface for text embedding models (OpenAI, Gemini, HuggingFace, or deterministic test)."""

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate dense embedding vectors for a batch of text chunks."""


class HashDemoEmbedder(EmbeddingProvider):
    """Zero-API deterministic 64-dim bag-of-words embedding for local testing and offline validation."""

    def __init__(self, dims: int = 64) -> None:
        self.dims = dims

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            vec = [0.0] * self.dims
            for token in text.lower().split():
                idx = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16) % self.dims
                vec[idx] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([round(v / norm, 6) for v in vec])
        return vectors


class VectorStoreAdapter(ABC):
    """Backend-agnostic Vector DB adapter (SQLite local store, Qdrant, or pgvector)."""

    @abstractmethod
    def delete_by_doc_ids(self, doc_ids: list[str]) -> int:
        """Delete all chunks belonging to outdated or removed source documents."""

    @abstractmethod
    def upsert_chunks(self, chunks: list[VectorChunk]) -> int:
        """Insert or update fresh document chunks."""

    @abstractmethod
    def search(self, query_embedding: list[float], top_k: int = 5, domain: str | None = None) -> list[dict[str, Any]]:
        """Retrieve top_k similar chunks using cosine similarity."""


class SqliteVectorStore(VectorStoreAdapter):
    """Lightweight local SQLite Vector DB for offline development and verification."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rag_chunks (
                chunk_id TEXT PRIMARY KEY,
                doc_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                domain TEXT NOT NULL,
                title TEXT NOT NULL,
                source_url TEXT NOT NULL,
                content TEXT NOT NULL,
                embedding_json TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_rag_doc_id ON rag_chunks(doc_id)")
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_rag_domain ON rag_chunks(domain)")
        self._conn.commit()

    def close(self) -> None:
        """Explicitly close the SQLite connection (releases WAL lock on Windows)."""
        if self._conn:
            self._conn.close()
            self._conn = None  # type: ignore[assignment]

    def delete_by_doc_ids(self, doc_ids: list[str]) -> int:
        if not doc_ids:
            return 0
        placeholders = ",".join("?" for _ in doc_ids)
        cur = self._conn.execute(f"DELETE FROM rag_chunks WHERE doc_id IN ({placeholders})", doc_ids)
        self._conn.commit()
        return cur.rowcount

    def upsert_chunks(self, chunks: list[VectorChunk]) -> int:
        if not chunks:
            return 0
        for ch in chunks:
            self._conn.execute(
                """
                INSERT INTO rag_chunks
                    (chunk_id, doc_id, chunk_index, domain, title, source_url, content, embedding_json, metadata_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(chunk_id) DO UPDATE SET
                    content = excluded.content,
                    embedding_json = excluded.embedding_json,
                    metadata_json = excluded.metadata_json,
                    updated_at = excluded.updated_at
                """,
                (
                    ch.chunk_id,
                    ch.doc_id,
                    ch.chunk_index,
                    ch.domain,
                    ch.title,
                    ch.source_url,
                    ch.content,
                    json.dumps(ch.embedding),
                    json.dumps(ch.metadata, ensure_ascii=False),
                    ch.updated_at,
                ),
            )
        self._conn.commit()
        return len(chunks)

    def search(self, query_embedding: list[float], top_k: int = 5, domain: str | None = None) -> list[dict[str, Any]]:
        sql = "SELECT chunk_id, doc_id, domain, title, source_url, content, embedding_json, metadata_json FROM rag_chunks"
        params: tuple[Any, ...] = ()
        if domain:
            sql += " WHERE domain = ?"
            params = (domain,)

        rows = self._conn.execute(sql, params).fetchall()

        scored: list[dict[str, Any]] = []
        for row in rows:
            emb = json.loads(row[6])
            score = sum(a * b for a, b in zip(query_embedding, emb))
            scored.append(
                {
                    "chunk_id": row[0],
                    "doc_id": row[1],
                    "domain": row[2],
                    "title": row[3],
                    "source_url": row[4],
                    "content": row[5],
                    "metadata": json.loads(row[7]),
                    "score": round(score, 4),
                }
            )
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]


class QdrantVectorStore(VectorStoreAdapter):
    """Production Qdrant adapter (requires `qdrant-client` installed and QDRANT_URL set)."""

    def __init__(self, url: str, collection_name: str = "navigo_rag", vector_size: int = 768) -> None:
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, VectorParams

        self.collection = collection_name
        self.client = QdrantClient(url=url)
        existing = [c.name for c in self.client.get_collections().collections]
        if collection_name not in existing:
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )

    def delete_by_doc_ids(self, doc_ids: list[str]) -> int:
        if not doc_ids:
            return 0
        from qdrant_client.models import FieldCondition, Filter, MatchAny

        self.client.delete(
            collection_name=self.collection,
            points_selector=Filter(must=[FieldCondition(key="doc_id", match=MatchAny(any=doc_ids))]),
        )
        return len(doc_ids)

    def upsert_chunks(self, chunks: list[VectorChunk]) -> int:
        if not chunks:
            return 0
        from qdrant_client.models import PointStruct

        points = [
            PointStruct(
                id=ch.chunk_id,
                vector=ch.embedding,
                payload={
                    "doc_id": ch.doc_id,
                    "chunk_index": ch.chunk_index,
                    "domain": ch.domain,
                    "title": ch.title,
                    "source_url": ch.source_url,
                    "content": ch.content,
                    "updated_at": ch.updated_at,
                    **ch.metadata,
                },
            )
            for ch in chunks
        ]
        self.client.upsert(collection_name=self.collection, points=points)
        return len(points)

    def search(self, query_embedding: list[float], top_k: int = 5, domain: str | None = None) -> list[dict[str, Any]]:
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        q_filter = Filter(must=[FieldCondition(key="domain", match=MatchValue(value=domain))]) if domain else None
        hits = self.client.search(
            collection_name=self.collection,
            query_vector=query_embedding,
            query_filter=q_filter,
            limit=top_k,
        )
        return [{"score": h.score, **(h.payload or {})} for h in hits]


class RagSynchronizer:
    """Applies incremental diffs to the Vector DB: deletes stale chunks, embeds & upserts new ones."""

    def __init__(
        self,
        vector_store: VectorStoreAdapter,
        embedder: EmbeddingProvider | None = None,
        chunk_size: int = 900,
        chunk_overlap: int = 150,
    ) -> None:
        self.vector_store = vector_store
        self.embedder = embedder or HashDemoEmbedder()
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def sync_diff(self, diff: DiffBatch) -> dict[str, int]:
        """Synchronize only added, modified, and removed documents into the Vector DB."""
        stale_doc_ids = [doc.doc_id for doc in diff.modified] + list(diff.removed_ids)
        deleted_count = self.vector_store.delete_by_doc_ids(stale_doc_ids)

        docs_to_index: list[RagDocument] = diff.added + diff.modified
        chunks_to_upsert: list[VectorChunk] = []
        now = utc_now_iso()

        raw_chunks: list[tuple[RagDocument, int, str]] = []
        for doc in docs_to_index:
            for idx, piece in enumerate(chunk_text(doc.content, self.chunk_size, self.chunk_overlap)):
                raw_chunks.append((doc, idx, piece))

        if raw_chunks:
            embeddings = self.embedder.embed([item[2] for item in raw_chunks])
            for (doc, idx, piece), emb in zip(raw_chunks, embeddings):
                chunk_uuid = hashlib.md5(f"{doc.doc_id}::{idx}".encode("utf-8")).hexdigest()
                chunks_to_upsert.append(
                    VectorChunk(
                        chunk_id=chunk_uuid,
                        doc_id=doc.doc_id,
                        chunk_index=idx,
                        domain=doc.domain,
                        title=doc.title,
                        source_url=doc.source_url,
                        content=piece,
                        embedding=emb,
                        metadata=doc.metadata,
                        updated_at=now,
                    )
                )

        upserted_count = self.vector_store.upsert_chunks(chunks_to_upsert)
        return {
            "docs_added": len(diff.added),
            "docs_modified": len(diff.modified),
            "docs_unchanged": len(diff.unchanged),
            "docs_removed": len(diff.removed_ids),
            "chunks_deleted": deleted_count,
            "chunks_upserted": upserted_count,
        }
