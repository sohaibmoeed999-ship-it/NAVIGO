"""Data models and constants for the NAVIGO citation-grounded RAG service."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

VALID_DOMAINS: tuple[str, ...] = (
    "universities",
    "courses",
    "scholarships",
    "visa_rules",
    "pakistan_docs",
    "missions_pakistan",
)


@dataclass(frozen=True)
class RagQueryRequest:
    """Input payload for POST /api/v1/rag/query."""

    query_text: str
    domain_filter: str | None = None
    top_k: int = 5


@dataclass(frozen=True)
class RetrievedChunk:
    """Single chunk returned by the vector store with verification metadata."""

    chunk_id: str
    doc_id: str
    domain: str
    title: str
    source_url: str
    content: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)
    updated_at: str | None = None
    verification_status: str = "Verified"


@dataclass(frozen=True)
class RagCitation:
    """Clickable source citation attached to a RAG response."""

    index: int
    chunk_id: str
    title: str
    domain: str
    source_url: str
    last_verified_at: str | None
    score: float
    verification_status: str
    excerpt: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RagQueryResponse:
    """Structured, citation-grounded response returned by the RAG service."""

    answer: str
    citations: list[RagCitation]
    warnings: list[str]
    verification_required: bool
    uncertainty_disclosed: bool
    pii_redacted: bool
    redacted_types: list[str]
    domain_filter: str | None
    sanitized_query: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["citations"] = [c.to_dict() for c in self.citations]
        return data
