"""Evidence-only answer synthesis with inline citations and zero hallucination."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod

from backend.app.rag.schemas import RagCitation, RetrievedChunk

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_WORD_RE = re.compile(r"[a-z0-9]{2,}", re.IGNORECASE)


def _best_excerpt(content: str, query_text: str, max_chars: int = 320) -> str:
    """Select the most relevant snippet from a chunk without altering facts."""
    cleaned = re.sub(r"\s+", " ", content).strip()
    if len(cleaned) <= max_chars:
        return cleaned

    query_words = {w.lower() for w in _WORD_RE.findall(query_text)}
    lines = [seg.strip() for seg in _SENTENCE_SPLIT_RE.split(content) if seg.strip()]
    if not lines:
        return cleaned[: max_chars - 3].rstrip() + "..."

    best_idx = 0
    best_hits = -1
    for idx, line in enumerate(lines):
        hits = sum(1 for w in query_words if w in line.lower())
        if hits > best_hits:
            best_hits = hits
            best_idx = idx

    # Combine best line and its neighbor if short
    snippet = lines[best_idx]
    if best_idx + 1 < len(lines) and len(snippet) + len(lines[best_idx + 1]) + 1 <= max_chars:
        snippet = f"{snippet} {lines[best_idx + 1]}"
    snippet = re.sub(r"\s+", " ", snippet).strip()
    if len(snippet) > max_chars:
        return snippet[: max_chars - 3].rstrip() + "..."
    return snippet


def resolve_clickable_url(chunk: RetrievedChunk) -> str:
    """Return a clickable HTTP(S) URL for a chunk, falling back to metadata.official_url."""
    for candidate in (chunk.source_url, str(chunk.metadata.get("official_url", ""))):
        if candidate.startswith("http://") or candidate.startswith("https://"):
            return candidate
    return "https://pakistan.diplo.de/pk-en"


def build_citations(chunks: list[RetrievedChunk], query_text: str) -> list[RagCitation]:
    """Convert retrieved chunks into numbered clickable citations."""
    citations: list[RagCitation] = []
    for idx, chunk in enumerate(chunks, start=1):
        title = re.sub(r"\s+", " ", chunk.title).strip() or "NAVIGO Knowledge Source"
        citations.append(
            RagCitation(
                index=idx,
                chunk_id=chunk.chunk_id,
                title=title,
                domain=chunk.domain,
                source_url=resolve_clickable_url(chunk),
                last_verified_at=chunk.updated_at,
                score=chunk.score,
                verification_status=chunk.verification_status,
                excerpt=_best_excerpt(chunk.content, query_text),
            )
        )
    return citations


class EvidenceSynthesizer(ABC):
    """Interface for synthesizing citation-grounded answers strictly from retrieved chunks."""

    @abstractmethod
    def synthesize(
        self,
        query_text: str,
        chunks: list[RetrievedChunk],
        citations: list[RagCitation],
    ) -> str:
        """Produce an evidence-only answer referencing citation indices [1], [2], ..."""


class ExtractiveEvidenceSynthesizer(EvidenceSynthesizer):
    """Zero-API deterministic synthesizer that formats only verified retrieved excerpts."""

    def synthesize(
        self,
        query_text: str,
        chunks: list[RetrievedChunk],
        citations: list[RagCitation],
    ) -> str:
        if not chunks or not citations:
            return ""

        bullet_lines: list[str] = ["Based on the retrieved NAVIGO sources:"]
        for cit in citations[:3]:
            bullet_lines.append(f"- {cit.excerpt} [{cit.index}]")
        return "\n".join(bullet_lines)
