"""Bot 3: Monitors German Embassy Pakistan (Islamabad/Karachi), Consular Portal, and uni-assist rules."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

from navigo_pipeline.models import BotOutput, RagDocument, VisaRuleRecord
from navigo_pipeline.scrapers.base import BaseScraper
from navigo_pipeline.utils.text_cleaner import html_to_clean_text


class VisaRulesScraperBot(BaseScraper):
    """Monitors volatile German student visa rules, blocked account amounts, and mission procedures."""

    bot_name = "visa_rules_bot"

    def run(self) -> BotOutput:
        rules: list[VisaRuleRecord] = []
        rag_docs: list[RagDocument] = []
        errors: list[str] = []

        for source in self.config.get("sources", []):
            url = source["url"]
            name = source.get("name", url)
            jurisdiction = source.get("jurisdiction", "All_Pakistan")

            res = self.http.get(url)
            if not res.ok:
                errors.append(f"[{self.bot_name}] {url}: {res.error or res.status_code}")
                continue

            title, clean_text = html_to_clean_text(res.text)
            if clean_text:
                rag_docs.append(
                    self.build_rag_doc(
                        doc_id=f"visa_rule::{re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')}",
                        bot_name=self.bot_name,
                        domain="visa_rules",
                        title=title or name,
                        content=clean_text[:10000],
                        source_url=res.url,
                        metadata={"jurisdiction": jurisdiction, "source_name": name},
                    )
                )

            rules.append(self.parse_visa_rule_page(res.text, res.url, name, jurisdiction))

        return BotOutput(
            bot_name=self.bot_name,
            sheet_records={"Visa_Rules": [r.to_dict() for r in rules]},
            rag_documents=rag_docs,
            errors=errors,
        )

    @staticmethod
    def parse_visa_rule_page(html: str, source_url: str, name: str, jurisdiction: str) -> VisaRuleRecord:
        """Extract financial thresholds, PDF checklist references, and rule summaries."""
        _, clean_text = html_to_clean_text(html)
        soup = BeautifulSoup(html, "html.parser")

        amount_match = re.search(r"((?:€|EUR)\s*[\d.,]+|\d[\d.,]+\s*(?:EUR|Euro))", clean_text, re.I)
        threshold = amount_match.group(1) if amount_match else "Verify latest Consular Portal figure"

        pdf_links = [
            a["href"]
            for a in soup.find_all("a", href=True)
            if ".pdf" in a["href"].lower() or "checklist" in a.get_text(" ", strip=True).lower()
        ]

        return VisaRuleRecord(
            rule_id=re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_"),
            topic=name,
            jurisdiction=jurisdiction,
            requirement_summary=clean_text[:450],
            required_documents="; ".join(pdf_links[:5]) if pdf_links else "See official page links",
            financial_threshold_eur=threshold,
            processing_notes="Monitored daily for Federal Foreign Office / Mission updates",
            official_url=source_url,
            source_url=source_url,
        )
