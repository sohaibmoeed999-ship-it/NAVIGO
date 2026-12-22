"""Bot 2: Scrapes German government/university scholarships and Pakistan HEC scholarship portals."""

from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from navigo_pipeline.models import BotOutput, RagDocument, ScholarshipRecord
from navigo_pipeline.scrapers.base import BaseScraper
from navigo_pipeline.utils.text_cleaner import html_to_clean_text


class ScholarshipScraperBot(BaseScraper):
    """Collects official funding programs from DAAD, Deutschlandstipendium, and HEC Pakistan."""

    bot_name = "scholarship_bot"

    def run(self) -> BotOutput:
        records: list[ScholarshipRecord] = []
        rag_docs: list[RagDocument] = []
        errors: list[str] = []

        for source in self.config.get("sources", []):
            url = source["url"]
            country_scope = source.get("country_scope", "Germany")
            res = self.http.get(url)
            if not res.ok:
                errors.append(f"[{self.bot_name}] {url}: {res.error or res.status_code}")
                continue

            title, clean_text = html_to_clean_text(res.text)
            if clean_text:
                rag_docs.append(
                    self.build_rag_doc(
                        doc_id=f"scholarship_page::{re.sub(r'[^a-z0-9]+', '_', source['name'].lower()).strip('_')}",
                        bot_name=self.bot_name,
                        domain="scholarships",
                        title=title or source["name"],
                        content=clean_text[:9000],
                        source_url=res.url,
                        metadata={"country_source": country_scope, "source_name": source["name"]},
                    )
                )

            records.extend(self.parse_scholarship_page(res.text, res.url, source["name"], country_scope))

        return BotOutput(
            bot_name=self.bot_name,
            sheet_records={"Scholarships": [r.to_dict() for r in records]},
            rag_documents=rag_docs,
            errors=errors,
        )

    @staticmethod
    def parse_scholarship_page(
        html: str,
        source_url: str,
        source_name: str,
        country_scope: str,
    ) -> list[ScholarshipRecord]:
        """Extract structured scholarship items from official DAAD, Deutschlandstipendium, or HEC HTML."""
        soup = BeautifulSoup(html, "html.parser")
        extracted: list[ScholarshipRecord] = []
        seen_titles: set[str] = set()

        candidates = soup.select(
            "article, .teaser, .card, .scholarship-item, tr, main li, .content li, "
            "a[href*='21148-scholarship-database'], a[href*='find-funding/'], a[href*='scholarships']"
        )
        for idx, node in enumerate(candidates[:80]):
            if node.name == "a":
                title = " ".join(node.get_text(" ", strip=True).split())
                parent_text = " ".join((node.parent.get_text(" ", strip=True) if node.parent else title).split())
                text = parent_text if len(parent_text) > len(title) else title
                href = node.get("href", "")
            else:
                heading = node.find(["h2", "h3", "h4", "strong", "a"])
                if not heading:
                    continue
                title = " ".join(heading.get_text(" ", strip=True).split())
                text = " ".join(node.get_text(" ", strip=True).split())
                link = node.find("a", href=True)
                href = link["href"] if link else ""

            norm_title = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
            skip_exact = {
                "scholarship database",
                "find scholarships",
                "scholarships funding",
                "scholarships and funding",
                "information for scholarship applicants",
                "funding options",
                "funding programmes for musicians artists",
                "about the daad",
                "daad information centre islamabad",
            }
            if (
                len(title) < 10
                or norm_title in seen_titles
                or norm_title in skip_exact
                or any(skip in norm_title for skip in ["cookie", "accessibility", "newsletter", "all addresses", "home", "menu", "privacy", "imprint"])
                or not re.search(r"scholar|stipend|epos|daad|hec|grant|fellow|deutschlandstipendium|funding", text, re.I)
            ):
                continue
            seen_titles.add(norm_title)

            stipend_match = re.search(r"(?:€|EUR|PKR|Rs\.?)\s*([\d.,]+)", text, re.I)
            if stipend_match:
                raw_sym = stipend_match.group(0).upper()
                unit = "PKR" if ("PKR" in raw_sym or "RS" in raw_sym) else "EUR"
                stipend = f"{stipend_match.group(1)} {unit}"
            else:
                stipend = "See official call"

            degrees = []
            if re.search(r"\bbachelor|undergraduate\b", text, re.I):
                degrees.append("Bachelor")
            if re.search(r"\bmaster|postgraduate\b", text, re.I):
                degrees.append("Master")
            if re.search(r"\bphd|doctoral\b", text, re.I):
                degrees.append("PhD")

            official_url = urljoin(source_url, href) if href else source_url
            is_open = bool(re.search(r"\bopen|apply now|active\b", text, re.I))

            extracted.append(
                ScholarshipRecord(
                    scholarship_id=f"schol_{idx}_{re.sub(r'[^a-z0-9]+', '_', title.lower())[:36]}",
                    title=title[:140],
                    provider=source_name,
                    country_source=country_scope,
                    eligible_degrees=", ".join(degrees) if degrees else "Master / Check Official Eligibility",
                    monthly_stipend_eur=stipend,
                    covers_health_insurance="insurance" in text.lower(),
                    reduces_blocked_account="daad" in text.lower() or "hec" in text.lower() or "€" in text,
                    application_window="Check official portal deadlines",
                    eligibility_summary=text[:350],
                    status="Open" if is_open else "Check_Portal",
                    official_url=official_url,
                    source_url=source_url,
                )
            )

        if not extracted:
            page_title = soup.title.get_text(" ", strip=True) if soup.title else source_name
            extracted.append(
                ScholarshipRecord(
                    scholarship_id=f"schol_root_{re.sub(r'[^a-z0-9]+', '_', source_name.lower())[:36]}",
                    title=page_title[:140],
                    provider=source_name,
                    country_source=country_scope,
                    eligible_degrees="Bachelor / Master (verify specific call)",
                    monthly_stipend_eur="See portal",
                    covers_health_insurance=False,
                    reduces_blocked_account=True,
                    application_window="See official portal",
                    eligibility_summary="Official funding portal monitored for updates.",
                    status="Check_Portal",
                    official_url=source_url,
                    source_url=source_url,
                )
            )
        return extracted
