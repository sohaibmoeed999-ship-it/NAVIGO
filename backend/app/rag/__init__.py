"""NAVIGO Citation-Grounded RAG Assistant Service."""

from backend.app.rag.pii import PiiRedactionResult, strip_pii
from backend.app.rag.retriever import RagRetriever
from backend.app.rag.schemas import (
    VALID_DOMAINS,
    RagCitation,
    RagQueryRequest,
    RagQueryResponse,
    RetrievedChunk,
)
from backend.app.rag.service import RagService, get_rag_service, query_rag
from backend.app.rag.synthesizer import EvidenceSynthesizer, ExtractiveEvidenceSynthesizer

__all__ = [
    "EvidenceSynthesizer",
    "ExtractiveEvidenceSynthesizer",
    "PiiRedactionResult",
    "RagCitation",
    "RagQueryRequest",
    "RagQueryResponse",
    "RagRetriever",
    "RagService",
    "RetrievedChunk",
    "VALID_DOMAINS",
    "get_rag_service",
    "query_rag",
    "strip_pii",
]
