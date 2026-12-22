"""Bot 4: Scrapes Pakistan-side document, attestation, police clearance, and health institutions."""

from __future__ import annotations

import re

from navigo_pipeline.models import BotOutput, PakistanDocumentRecord, RagDocument
from navigo_pipeline.scrapers.base import BaseScraper
from navigo_pipeline.utils.text_cleaner import html_to_clean_text


class PakistanDocsScraperBot(BaseScraper):
    """Collects official procedures from HEC, IBCC, MOFA Apostille, Police portals, and health guidelines."""

    bot_name = "pakistan_docs_bot"

    def run(self) -> BotOutput:
        records: list[PakistanDocumentRecord] = []
        rag_docs: list[RagDocument] = []
        errors: list[str] = []

        for source in self.config.get("sources", []):
            url = source["url"]
            institution = source.get("institution", source.get("name", url))
            category = source.get("category", "General")

            res = self.http.get(url)
            if not res.ok:
                errors.append(f"[{self.bot_name}] {url}: {res.error or res.status_code}")
                continue

            title, clean_text = html_to_clean_text(res.text)
            if clean_text:
                rag_docs.append(
                    self.build_rag_doc(
                        doc_id=f"pk_doc::{re.sub(r'[^a-z0-9]+', '_', institution.lower() + '_' + category.lower()).strip('_')}",
                        bot_name=self.bot_name,
                        domain="pakistan_docs",
                        title=title or f"{institution} — {category}",
                        content=clean_text[:9000],
                        source_url=res.url,
                        metadata={"institution": institution, "category": category, "country": "Pakistan"},
                    )
                )

            records.append(self.parse_institution_page(clean_text, res.url, institution, category))

        return BotOutput(
            bot_name=self.bot_name,
            sheet_records={"Pakistan_Documents": [r.to_dict() for r in records]},
            rag_documents=rag_docs,
            errors=errors,
        )

    @staticmethod
    def parse_institution_page(
        clean_text: str,
        source_url: str,
        institution: str,
        category: str,
    ) -> PakistanDocumentRecord:
        """Normalize institution process details into a structured Excel/DB record."""
        timeline_match = re.search(r"(\d+\s*(?:working\s*)?(?:days?|weeks?|hours?))", clean_text, re.I)
        fee_match = re.search(r"((?:PKR|Rs\.?|€|EUR)\s*[\d.,]+)", clean_text, re.I)
        inst_lower = institution.lower()
        province = "ICT" if "islamabad" in inst_lower else ("Punjab" if "punjab" in inst_lower else "Federal")

        validity = "Verify apostille / MOFA / translation requirements per German mission checklist"
        if fee_match:
            validity = f"Fee mentioned: {fee_match.group(1)}. {validity}"

        return PakistanDocumentRecord(
            doc_id=re.sub(r"[^a-z0-9]+", "_", f"{institution}_{category}".lower()).strip("_"),
            document_name=category,
            institution_name=institution,
            category=category,
            province_scope=province,
            online_portal_url=source_url,
            process_steps=clean_text[:450],
            estimated_timeline=timeline_match.group(1) if timeline_match else "Check official portal",
            validity_notes=validity,
            source_url=source_url,
        )
