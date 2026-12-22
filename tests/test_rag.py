"""Unit and integration tests for backend/app/rag/."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from backend.app.rag import (
    EvidenceSynthesizer,
    RagCitation,
    RagQueryRequest,
    RagRetriever,
    RagService,
    RetrievedChunk,
    query_rag,
    strip_pii,
)
from navigo_pipeline.storage.rag_sync import HashDemoEmbedder

REAL_RAG_DB = Path(__file__).resolve().parents[1] / "data" / "rag_vectors.db"


class _FakeApsSynthesizer(EvidenceSynthesizer):
    def synthesize(
        self,
        query_text: str,
        chunks: list[RetrievedChunk],
        citations: list[RagCitation],
    ) -> str:
        return "Pakistani students require APS before applying to German universities [1]."


class _SpyRetriever(RagRetriever):
    def __init__(self) -> None:
        super().__init__(db_path=REAL_RAG_DB, embedder=HashDemoEmbedder())
        self.seen_queries: list[str] = []

    def retrieve(
        self,
        query_text: str,
        top_k: int = 5,
        domain_filter: str | None = None,
    ) -> list[RetrievedChunk]:
        self.seen_queries.append(query_text)
        return super().retrieve(query_text, top_k=top_k, domain_filter=domain_filter)


class RagServiceTests(unittest.TestCase):
    def test_pii_stripping_br016(self) -> None:
        raw = (
            "My CNIC is 35202-1234567-1, passport AB1234567, email student@example.pk, "
            "phone +92 300 1234567, IBAN PK36SCBL0000001123456702. Do I need IBCC attestation?"
        )
        res = strip_pii(raw)
        self.assertTrue(res.pii_redacted)
        self.assertCountEqual(res.redacted_types, ["CNIC", "EMAIL", "IBAN", "PHONE", "PASSPORT"])
        for secret in ("35202-1234567-1", "AB1234567", "student@example.pk", "1234567", "PK36SCBL"):
            self.assertNotIn(secret, res.sanitized_text)

    def test_pii_never_reaches_retriever(self) -> None:
        spy = _SpyRetriever()
        svc = RagService(retriever=spy)
        resp = svc.query(
            RagQueryRequest(
                query_text="My CNIC is 61101-7654321-9 and email ali@test.com. How does HEC attestation work?",
                domain_filter="pakistan_docs",
            )
        )
        self.assertTrue(resp.pii_redacted)
        self.assertEqual(len(spy.seen_queries), 1)
        self.assertNotIn("61101-7654321-9", spy.seen_queries[0])
        self.assertNotIn("ali@test.com", spy.seen_queries[0])

    def test_quetta_honorary_consul_verification_required(self) -> None:
        if not REAL_RAG_DB.exists():
            self.skipTest("data/rag_vectors.db not present")

        resp = query_rag("What are Quetta Honorary Consul fees and services?", domain_filter="missions_pakistan")
        self.assertTrue(resp.verification_required)
        self.assertTrue(any("Verification Required" in w for w in resp.warnings))
        self.assertIn("Verification Required", resp.answer)
        self.assertIn("Karachi", resp.answer)
        self.assertGreater(len(resp.citations), 0)
        for cit in resp.citations:
            self.assertTrue(cit.source_url.startswith("https://"))

    def test_zero_aps_pakistan_br001(self) -> None:
        if not REAL_RAG_DB.exists():
            self.skipTest("data/rag_vectors.db not present")

        resp = query_rag("Do Pakistani students need an APS certificate for Germany?")
        self.assertIn("Pakistan does not have an APS", resp.answer)
        self.assertIn("NOT required for Pakistani applicants", resp.answer)

    def test_post_synthesis_aps_claim_is_blocked(self) -> None:
        svc = RagService(retriever=_SpyRetriever(), synthesizer=_FakeApsSynthesizer())
        resp = svc.query(RagQueryRequest(query_text="German university admission requirements"))
        self.assertNotIn("Pakistani students require APS", resp.answer)
        self.assertIn("do not require APS", resp.answer)

    def test_domain_filter_and_clickable_citations(self) -> None:
        if not REAL_RAG_DB.exists():
            self.skipTest("data/rag_vectors.db not present")

        resp = query_rag("HEC degree attestation MOFA", domain_filter="pakistan_docs", top_k=3)
        self.assertFalse(resp.uncertainty_disclosed)
        self.assertGreater(len(resp.citations), 0)
        self.assertLessEqual(len(resp.citations), 3)
        for cit in resp.citations:
            self.assertEqual(cit.domain, "pakistan_docs")
            self.assertTrue(cit.source_url.startswith("http"))
            self.assertIsNotNone(cit.last_verified_at)

        # Ensure JSON serializability for FastAPI response
        serialized = json.dumps(resp.to_dict())
        self.assertIn("source_url", serialized)

    def test_invalid_domain_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            query_rag("test query", domain_filter="invalid_domain")

    def test_uncertainty_disclosure_on_unmatched_query(self) -> None:
        if not REAL_RAG_DB.exists():
            self.skipTest("data/rag_vectors.db not present")

        resp = query_rag("xyzzyplugh987654321 qwertyuiopasdf")
        self.assertTrue(resp.uncertainty_disclosed)
        self.assertEqual(resp.citations, [])
        self.assertIn("https://pakistan.diplo.de/pk-en", resp.answer)


if __name__ == "__main__":
    unittest.main()
