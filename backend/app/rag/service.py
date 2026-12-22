"""Public RAG query service for POST /api/v1/rag/query."""

from __future__ import annotations

from backend.app.rag.guards import (
    UNCERTAINTY_FALLBACK_MESSAGE,
    collect_verification_warnings,
    sanitize_aps_claims,
)
from backend.app.rag.pii import strip_pii
from backend.app.rag.retriever import RagRetriever
from backend.app.rag.schemas import RagQueryRequest, RagQueryResponse, RetrievedChunk
from backend.app.rag.synthesizer import (
    EvidenceSynthesizer,
    ExtractiveEvidenceSynthesizer,
    build_citations,
)

DEFAULT_MIN_SCORE_THRESHOLD = 0.15


class RagService:
    """Orchestrates PII stripping, retrieval, evidence-only synthesis, and domain safety rules."""

    def __init__(
        self,
        retriever: RagRetriever | None = None,
        synthesizer: EvidenceSynthesizer | None = None,
        min_score_threshold: float = DEFAULT_MIN_SCORE_THRESHOLD,
    ) -> None:
        self.retriever = retriever or RagRetriever()
        self.synthesizer = synthesizer or ExtractiveEvidenceSynthesizer()
        self.min_score_threshold = min_score_threshold

    def query(self, request: RagQueryRequest) -> RagQueryResponse:
        """Execute a citation-grounded RAG query enforcing BR-001, BR-003, BR-014, and BR-016."""
        # 1. Strip PII before embedding, retrieval, or synthesis (BR-016)
        pii_result = strip_pii(request.query_text)
        sanitized_query = pii_result.sanitized_text

        # 2. Retrieve top-k chunks with optional domain filter
        chunks: list[RetrievedChunk] = self.retriever.retrieve(
            query_text=sanitized_query,
            top_k=request.top_k,
            domain_filter=request.domain_filter,
        )

        # 3. Check similarity threshold / empty retrieval (FR-AI-002)
        top_score = max((c.score for c in chunks), default=0.0)
        uncertainty_disclosed = (not chunks) or (top_score < self.min_score_threshold)

        # Keep only chunks that meet a minimal relevance floor when not in fallback
        relevant_chunks = (
            [c for c in chunks if c.score >= self.min_score_threshold]
            if not uncertainty_disclosed
            else []
        )

        # 4. Build clickable citations
        citations = build_citations(relevant_chunks, sanitized_query)

        # 5. Collect Verification Required warnings (BR-003, BR-014, FR-AI-002)
        warnings, verification_required = collect_verification_warnings(
            sanitized_query, relevant_chunks or chunks
        )

        # 6. Synthesize evidence-only answer or uncertainty disclosure
        if uncertainty_disclosed:
            answer = UNCERTAINTY_FALLBACK_MESSAGE
        else:
            answer = self.synthesizer.synthesize(sanitized_query, relevant_chunks, citations)

        # 7. Enforce zero APS Pakistan claims (BR-001)
        answer = sanitize_aps_claims(answer, sanitized_query, relevant_chunks)

        # 8. Prepend Verification Required banner if triggered
        if warnings:
            warning_block = "\n".join(warnings)
            answer = f"{warning_block}\n\n{answer}"

        return RagQueryResponse(
            answer=answer,
            citations=citations,
            warnings=warnings,
            verification_required=verification_required,
            uncertainty_disclosed=uncertainty_disclosed,
            pii_redacted=pii_result.pii_redacted,
            redacted_types=pii_result.redacted_types,
            domain_filter=request.domain_filter,
            sanitized_query=sanitized_query,
        )


_default_service: RagService | None = None


def get_rag_service() -> RagService:
    """Return a singleton RagService instance for FastAPI dependency injection."""
    global _default_service
    if _default_service is None:
        _default_service = RagService()
    return _default_service


def query_rag(
    query_text: str,
    domain_filter: str | None = None,
    top_k: int = 5,
) -> RagQueryResponse:
    """Convenience function for POST /api/v1/rag/query handlers."""
    return get_rag_service().query(
        RagQueryRequest(query_text=query_text, domain_filter=domain_filter, top_k=top_k)
    )
