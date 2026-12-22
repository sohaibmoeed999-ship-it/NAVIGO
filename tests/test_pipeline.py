"""Unit tests verifying scrapers, robots.txt enforcement, Excel export, hash diffs, and RAG sync."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from navigo_pipeline.models import RagDocument
from navigo_pipeline.scrapers.pakistan_docs_bot import PakistanDocsScraperBot
from navigo_pipeline.scrapers.scholarship_bot import ScholarshipScraperBot
from navigo_pipeline.scrapers.university_bot import UniversityScraperBot
from navigo_pipeline.scrapers.visa_rules_bot import VisaRulesScraperBot
from navigo_pipeline.storage.change_tracker import ChangeTracker
from navigo_pipeline.storage.excel_exporter import ExcelExporter
from navigo_pipeline.storage.rag_sync import HashDemoEmbedder, RagSynchronizer, SqliteVectorStore
from navigo_pipeline.utils.hashing import compute_content_hash
from navigo_pipeline.utils.http_client import PoliteHttpClient


class FakeResponse:
    def __init__(self, url: str, status_code: int, text: str) -> None:
        self.url = url
        self.status_code = status_code
        self.text = text


class FakeSession:
    def __init__(self, routes: dict[str, tuple[int, str]]) -> None:
        self.routes = routes
        self.headers: dict[str, str] = {}

    def get(self, url: str, timeout: int = 20) -> FakeResponse:
        status, body = self.routes.get(url, (404, ""))
        return FakeResponse(url=url, status_code=status, text=body)


class PipelineTests(unittest.TestCase):
    def test_robots_txt_blocks_disallowed_paths(self) -> None:
        session = FakeSession(
            {
                "https://example.org/robots.txt": (200, "User-agent: *\nDisallow: /private\n"),
                "https://example.org/private/secret": (200, "secret"),
                "https://example.org/public/page": (200, "<html><body><main>Hello world</main></body></html>"),
            }
        )
        client = PoliteHttpClient("NavigoResearchBot/1.0", min_delay_seconds=0.0, session=session)  # type: ignore[arg-type]

        blocked = client.get("https://example.org/private/secret")
        self.assertFalse(blocked.ok)
        self.assertEqual(blocked.error, "Blocked by robots.txt")

        allowed = client.get("https://example.org/public/page")
        self.assertTrue(allowed.ok)
        self.assertIn("Hello world", allowed.text)

    def test_university_bot_extracts_factual_cards_and_official_de_link(self) -> None:
        index_html = """
        <html><body>
          <a href="/universities/albert-ludwigs-universitaet-freiburg">
            <h3>Albert-Ludwigs-Universität Freiburg</h3>
            Freiburg im Breisgau • University Tuition Fees Yes Ownership Public English Prog. 25 German Prog. 90
          </a>
        </body></html>
        """
        detail_html = """
        <html><body>
          <a href="https://www.uni-freiburg.de/admissions">Official University Portal</a>
        </body></html>
        """
        uni_official_html = """
        <html><head><title>Uni Freiburg Admissions</title></head>
        <body><main>Non-EU tuition is 1500 EUR per semester. Deadline 15 July.</main></body></html>
        """
        session = FakeSession(
            {
                "https://www.visaflow.app/robots.txt": (200, "User-agent: *\nDisallow: /access-restricted\n"),
                "https://www.visaflow.app/universities": (200, index_html),
                "https://www.visaflow.app/universities?c0552304_page=2": (200, "<html><body></body></html>"),
                "https://www.visaflow.app/universities/albert-ludwigs-universitaet-freiburg": (200, detail_html),
                "https://www.uni-freiburg.de/robots.txt": (404, ""),
                "https://www.uni-freiburg.de/admissions": (200, uni_official_html),
            }
        )
        client = PoliteHttpClient("NavigoResearchBot/1.0", min_delay_seconds=0.0, session=session)  # type: ignore[arg-type]
        bot = UniversityScraperBot(
            http_client=client,
            config={
                "target_count": 50,
                "sources": [{"name": "Index", "url": "https://www.visaflow.app/universities", "role": "factual_discovery_index"}],
            },
        )
        output = bot.run()
        self.assertEqual(len(output.sheet_records["Universities"]), 1)
        uni = output.sheet_records["Universities"][0]
        self.assertEqual(uni["english_program_count"], 25)
        self.assertEqual(uni["german_program_count"], 90)
        self.assertEqual(uni["official_url"], "https://www.uni-freiburg.de/admissions")
        self.assertEqual(len(output.rag_documents), 1)
        self.assertIn("1500 EUR per semester", output.rag_documents[0].content)

    def test_scholarship_visa_and_pakistan_bots_parse_cleanly(self) -> None:
        schol_html = """
        <html><body><article>
          <h3>DAAD EPOS Master Scholarship</h3>
          <p>Monthly stipend €992 plus health insurance for Master students. Open now.</p>
          <a href="https://www.daad.de/epos">Apply</a>
        </article></body></html>
        """
        visa_html = """
        <html><head><title>German Embassy Islamabad</title></head>
        <body><main>
          Students must prove 11,904 EUR in a blocked account.
          <a href="https://pakistan.diplo.de/checklist.pdf">Student Visa Checklist PDF</a>
        </main></body></html>
        """
        pk_html = """
        <html><head><title>HEC Attestation</title></head>
        <body><main>Apply online via HEC e-Services. Processing takes 5 working days.</main></body></html>
        """
        session = FakeSession(
            {
                "https://www.daad.de/robots.txt": (404, ""),
                "https://www.daad.de/en/studying-in-germany/scholarships/": (200, schol_html),
                "https://pakistan.diplo.de/robots.txt": (404, ""),
                "https://pakistan.diplo.de/pk-en/service": (200, visa_html),
                "https://eservices.hec.gov.pk/robots.txt": (404, ""),
                "https://eservices.hec.gov.pk/": (200, pk_html),
            }
        )
        client = PoliteHttpClient("NavigoResearchBot/1.0", min_delay_seconds=0.0, session=session)  # type: ignore[arg-type]

        s_out = ScholarshipScraperBot(
            client, {"sources": [{"name": "DAAD", "url": "https://www.daad.de/en/studying-in-germany/scholarships/", "country_scope": "Germany"}]}
        ).run()
        self.assertEqual(s_out.sheet_records["Scholarships"][0]["monthly_stipend_eur"], "992 EUR")

        v_out = VisaRulesScraperBot(
            client, {"sources": [{"name": "Islamabad Mission", "url": "https://pakistan.diplo.de/pk-en/service", "jurisdiction": "Islamabad"}]}
        ).run()
        self.assertIn("11,904 EUR", v_out.sheet_records["Visa_Rules"][0]["financial_threshold_eur"])

        p_out = PakistanDocsScraperBot(
            client, {"sources": [{"institution": "HEC Pakistan", "category": "Degree Attestation", "url": "https://eservices.hec.gov.pk/"}]}
        ).run()
        self.assertEqual(p_out.sheet_records["Pakistan_Documents"][0]["estimated_timeline"], "5 working days")

    def test_change_tracker_excel_and_incremental_rag_sync(self) -> None:
        tmp = tempfile.mkdtemp()
        try:
            tmp_path = Path(tmp)
            tracker = ChangeTracker(tmp_path / "state.db")
            store = SqliteVectorStore(tmp_path / "rag.db")
            embedder = HashDemoEmbedder()
            rag_sync = RagSynchronizer(vector_store=store, embedder=embedder, chunk_size=200, chunk_overlap=30)

            def make_doc(doc_id: str, text: str) -> RagDocument:
                meta = {"country": "Pakistan"}
                return RagDocument(
                    doc_id=doc_id,
                    bot_name="visa_rules_bot",
                    domain="visa_rules",
                    title="Embassy Rule",
                    content=text,
                    source_url="https://pakistan.diplo.de/pk-en/service",
                    metadata=meta,
                    content_hash=compute_content_hash(text, meta),
                )

            # Run 1: initial add
            d1 = tracker.diff_and_commit("visa_rules_bot", [make_doc("rule_1", "Blocked account is 11904 EUR per year.")])
            stats1 = rag_sync.sync_diff(d1)
            self.assertEqual(stats1["docs_added"], 1)
            self.assertEqual(stats1["chunks_upserted"], 1)

            # Run 2: identical content -> 0 changes, 0 re-embeds
            d2 = tracker.diff_and_commit("visa_rules_bot", [make_doc("rule_1", "Blocked account   is 11904 EUR per year.")])
            stats2 = rag_sync.sync_diff(d2)
            self.assertEqual(stats2["docs_unchanged"], 1)
            self.assertEqual(stats2["chunks_upserted"], 0)

            # Run 3: modified embassy rule -> stale chunk deleted, new chunk upserted
            d3 = tracker.diff_and_commit("visa_rules_bot", [make_doc("rule_1", "Blocked account updated to 12500 EUR per year.")])
            stats3 = rag_sync.sync_diff(d3)
            self.assertEqual(stats3["docs_modified"], 1)
            self.assertEqual(stats3["chunks_deleted"], 1)
            self.assertEqual(stats3["chunks_upserted"], 1)

            hits = store.search(embedder.embed(["12500 EUR"])[0], top_k=3, domain="visa_rules")
            self.assertEqual(len(hits), 1)
            self.assertIn("12500", hits[0]["content"])

            # Export Excel or CSV fallback
            exporter = ExcelExporter(tmp_path / "excel")
            files = exporter.export_master_workbook({"Visa_Rules": [{"rule_id": "rule_1", "threshold": "12500 EUR"}]})
            self.assertTrue(len(files) >= 1)
            self.assertTrue(files[0].exists())
        finally:
            # Explicitly close SQLite connections to release WAL locks before cleanup
            tracker.close()
            store.close()
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
