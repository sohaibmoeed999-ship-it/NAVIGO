"""Bot 1: Scrapes top 50 German universities, courses (EN+DE, Bachelor/Master), and official sources."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from navigo_pipeline.models import BotOutput, CourseRecord, RagDocument, UniversityRecord
from navigo_pipeline.scrapers.base import BaseScraper
from navigo_pipeline.utils.text_cleaner import html_to_clean_text


class UniversityScraperBot(BaseScraper):
    """Collects factual German university & course metadata from DAAD, Hochschulkompass, and factual indexes."""

    bot_name = "university_bot"

    def run(self) -> BotOutput:
        target_count = int(self.config.get("target_count", 50))
        universities: dict[str, UniversityRecord] = {}
        courses: list[CourseRecord] = []
        rag_docs: list[RagDocument] = []
        errors: list[str] = []

        for source in self.config.get("sources", []):
            url = source["url"]
            role = source.get("role", "")
            if role == "curated_top_50":
                self._load_curated_top_50(url, universities, errors)
            elif role == "factual_discovery_index":
                self._collect_from_factual_index(url, target_count, universities, errors)
            elif role == "daad_courses_api":
                max_courses = int(source.get("max_courses", 2500))
                self._collect_from_daad_api(url, max_courses, courses, rag_docs, errors)
            else:
                self._collect_from_official_portal(url, source.get("name", url), courses, rag_docs, errors)

        # Populate live English / German course counts per university from the DAAD catalog.
        self._populate_program_counts(universities, courses)

        # Rank universities prioritizing English+German program breadth & tuition-free status, capped at target_count.
        ranked = sorted(
            universities.values(),
            key=lambda u: (u.tuition_free_eu, u.english_program_count + u.german_program_count, u.english_program_count),
            reverse=True,
        )[:target_count]

        for idx, uni in enumerate(ranked, start=1):
            print(f"[university_bot] ({idx}/{len(ranked)}) Resolving {uni.name}...", flush=True)
            if not uni.official_url and uni.source_url:
                uni.official_url = self._discover_official_university_url(uni.source_url)

            # Verify official university admissions page when available for RAG facts.
            if uni.official_url and uni.official_url.startswith("http"):
                res = self.http.get(uni.official_url)
                if res.ok:
                    title, text = html_to_clean_text(res.text)
                    if text:
                        rag_docs.append(
                            self.build_rag_doc(
                                doc_id=f"uni_official::{uni.university_id}",
                                bot_name=self.bot_name,
                                domain="universities",
                                title=title or uni.name,
                                content=self._format_uni_rag_summary(uni, text[:4000]),
                                source_url=uni.official_url,
                                metadata={"university": uni.name, "state": uni.federal_state, "city": uni.city},
                            )
                        )
                        continue

            rag_docs.append(
                self.build_rag_doc(
                    doc_id=f"uni_fact::{uni.university_id}",
                    bot_name=self.bot_name,
                    domain="universities",
                    title=f"{uni.name} — Factual Profile",
                    content=self._format_uni_rag_summary(uni, ""),
                    source_url=uni.source_url,
                    metadata={"university": uni.name, "state": uni.federal_state, "city": uni.city},
                )
            )

        return BotOutput(
            bot_name=self.bot_name,
            sheet_records={
                "Universities": [u.to_dict() for u in ranked],
                "Courses": [c.to_dict() for c in courses],
            },
            rag_documents=rag_docs,
            errors=errors,
        )

    def _collect_from_factual_index(
        self,
        base_url: str,
        target_count: int,
        universities: dict[str, UniversityRecord],
        errors: list[str],
    ) -> None:
        """Extract strictly factual university cards (never editorial prose) and follow official .de links."""
        max_pages = 5
        for page_num in range(1, max_pages + 1):
            page_url = base_url if page_num == 1 else f"{base_url}?c0552304_page={page_num}"
            res = self.http.get(page_url)
            if not res.ok:
                errors.append(f"[{self.bot_name}] {page_url}: {res.error or res.status_code}")
                break

            parsed_items = self.parse_factual_directory_html(res.text, base_url)
            if not parsed_items:
                break
            for uni in parsed_items:
                universities.setdefault(uni.university_id, uni)
            if len(universities) >= target_count * 2:
                break

    def parse_factual_directory_html(self, html: str, base_url: str) -> list[UniversityRecord]:
        """Parse factual directory cards (name, city, type, tuition flag, EN/DE counts, slug)."""
        soup = BeautifulSoup(html, "html.parser")
        results: list[UniversityRecord] = []

        for link in soup.find_all("a", href=True):
            href = link["href"]
            if "/universities/" not in href or href.rstrip("/").endswith("/universities"):
                continue

            card_text = " ".join(link.get_text(" ", strip=True).split())
            if len(card_text) < 4:
                continue

            slug = href.rstrip("/").split("/")[-1]
            eng_match = re.search(r"English\s*Prog\.?\s*(\d+)", card_text, re.IGNORECASE)
            ger_match = re.search(r"German\s*Prog\.?\s*(\d+)", card_text, re.IGNORECASE)
            tuition_match = re.search(r"Tuition\s*Fees\s*(Yes|No)", card_text, re.IGNORECASE)
            owner_match = re.search(r"Ownership\s*(Public|Private(?:\s*\(church\))?)", card_text, re.IGNORECASE)

            eng_count = int(eng_match.group(1)) if eng_match else 0
            ger_count = int(ger_match.group(1)) if ger_match else 0
            has_tuition = tuition_match.group(1).lower() == "yes" if tuition_match else False
            ownership = owner_match.group(1) if owner_match else "Public"

            heading = link.find(["h2", "h3", "h4"])
            name = heading.get_text(" ", strip=True) if heading else slug.replace("-", " ").title()

            city = ""
            inst_type = "University"
            bullet_match = re.search(r"([A-Za-zÄÖÜäöüß\-\s]+?)\s*•\s*([A-Za-z\s&]+?)(?:\s+Tuition|$)", card_text)
            if bullet_match:
                city_raw = bullet_match.group(1)
                if city_raw.lower().startswith(name.lower()):
                    city_raw = city_raw[len(name) :]
                city = city_raw.strip(" -–•")
                inst_type = bullet_match.group(2).strip()

            federal_state = self._infer_federal_state(city)
            full_card_url = urljoin(base_url, href)

            results.append(
                UniversityRecord(
                    university_id=slug,
                    name=name,
                    city=city,
                    federal_state=federal_state,
                    institution_type=inst_type,
                    ownership=ownership,
                    tuition_free_eu=not has_tuition,
                    non_eu_tuition_eur="Check official page" if has_tuition else "0 (Public tuition-free; check semester fee)",
                    semester_fee_eur="Check official page",
                    english_program_count=eng_count,
                    german_program_count=ger_count,
                    supports_bachelor=True,
                    supports_master=True,
                    deutschlandstipendium_available=True,
                    application_route="Check uni-assist or university portal",
                    official_url="",
                    source_url=full_card_url,
                )
            )
        return results

    def _discover_official_university_url(self, profile_url: str) -> str:
        """Fetch factual profile link only to extract the cited official .de university URL."""
        res = self.http.get(profile_url)
        if not res.ok:
            return ""
        soup = BeautifulSoup(res.text, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("http") and ".de" in href and "visaflow" not in href:
                return href
        return ""

    def _load_curated_top_50(
        self,
        yaml_path: str,
        universities: dict[str, UniversityRecord],
        errors: list[str],
    ) -> None:
        """Load the institutionally ranked Top 50 German universities (DFG/Excellence/TU9/U15/UAS7)."""
        from pathlib import Path
        import yaml

        path = Path(yaml_path)
        if not path.exists():
            errors.append(f"[{self.bot_name}] Curated university file not found: {yaml_path}")
            return

        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}

        for item in data.get("universities", []):
            uid = item["university_id"]
            universities[uid] = UniversityRecord(
                university_id=uid,
                name=item["name"],
                city=item.get("city", ""),
                federal_state=item.get("federal_state", ""),
                institution_type=item.get("institution_type", "University"),
                ownership=item.get("ownership", "Public"),
                tuition_free_eu=bool(item.get("tuition_free_eu", True)),
                non_eu_tuition_eur=item.get("non_eu_tuition_eur", "0 (Public tuition-free; check semester fee)"),
                semester_fee_eur="Check official portal (~85-420 EUR)",
                english_program_count=0,
                german_program_count=0,
                supports_bachelor=True,
                supports_master=True,
                deutschlandstipendium_available=True,
                application_route=item.get("application_route", "uni-assist or Direct Portal"),
                official_url=item.get("official_url", ""),
                source_url=item.get("official_url", ""),
            )

    @staticmethod
    def _populate_program_counts(
        universities: dict[str, UniversityRecord],
        courses: list[CourseRecord],
    ) -> None:
        """Count scraped English & German courses per university using exact/alias matching."""
        if not courses or not universities:
            return

        aliases: dict[str, tuple[str, ...]] = {
            "lmu-munich": ("ludwig-maximilians", "lmu"),
            "tu-munich": ("technical university of munich", "technische universität münchen", "tum"),
            "rwth-aachen": ("rwth aachen",),
            "uni-heidelberg": ("heidelberg university", "universität heidelberg"),
            "fu-berlin": ("freie universität berlin", "free university of berlin"),
            "hu-berlin": ("humboldt-universität zu berlin", "humboldt university"),
            "tu-berlin": ("technische universität berlin", "technical university of berlin", "tu berlin"),
            "uni-bonn": ("university of bonn", "universität bonn"),
            "uni-goettingen": ("university of göttingen", "georg-august-universität"),
            "uni-freiburg": ("university of freiburg", "albert-ludwigs-universität"),
            "uni-tuebingen": ("university of tübingen", "eberhard karls universität"),
            "uni-hamburg": ("universität hamburg", "university of hamburg"),
            "uni-koeln": ("university of cologne", "universität zu köln"),
            "goethe-frankfurt": ("goethe university", "goethe-universität"),
            "kit-karlsruhe": ("karlsruhe institute of technology", "kit"),
            "tu-dresden": ("tu dresden", "technische universität dresden"),
            "uni-muenster": ("university of münster", "universität münster"),
            "fau-erlangen": ("erlangen-nürnberg", "fau"),
            "uni-wuerzburg": ("universität würzburg", "university of würzburg"),
            "luh-hannover": ("leibniz universität hannover", "leibniz university hannover"),
            "tu-darmstadt": ("tu darmstadt", "technische universität darmstadt"),
            "uni-stuttgart": ("university of stuttgart", "universität stuttgart"),
            "tu-braunschweig": ("tu braunschweig", "technische universität braunschweig"),
            "uni-leipzig": ("leipzig university", "universität leipzig"),
            "uni-mainz": ("johannes gutenberg", "university of mainz"),
            "uni-bochum": ("ruhr university bochum", "ruhr-universität bochum"),
            "uni-duisburg-essen": ("duisburg-essen",),
            "uni-jena": ("friedrich schiller", "university of jena"),
            "uni-kiel": ("kiel university", "christian-albrechts"),
            "uni-konstanz": ("university of konstanz", "universität konstanz"),
            "uni-bremen": ("university of bremen", "universität bremen"),
            "tu-dortmund": ("tu dortmund",),
            "uni-regensburg": ("university of regensburg", "universität regensburg"),
            "uni-giessen": ("justus liebig", "giessen", "gießen"),
            "uni-marburg": ("philipps-universität marburg", "university of marburg"),
            "uni-ulm": ("ulm university", "universität ulm"),
            "uni-saarland": ("saarland university", "universität des saarlandes"),
            "uni-potsdam": ("university of potsdam", "universität potsdam"),
            "uni-halle": ("halle-wittenberg", "martin luther"),
            "uni-bielefeld": ("bielefeld university", "universität bielefeld"),
            "uni-mannheim": ("university of mannheim", "universität mannheim"),
            "rptu-kaiserslautern": ("rptu", "kaiserslautern"),
            "uni-paderborn": ("paderborn university", "universität paderborn"),
            "fh-aachen": ("fh aachen", "aachen university of applied sciences"),
            "th-koeln": ("th köln", "cologne university of applied sciences"),
            "haw-hamburg": ("haw hamburg", "hamburg university of applied sciences"),
            "hm-munich": ("munich university of applied sciences", "hochschule münchen"),
            "fh-muenster": ("fh münster", "münster university of applied sciences"),
            "hwr-berlin": ("berlin school of economics and law", "hwr berlin"),
            "hs-bremen": ("bremen university of applied sciences", "hochschule bremen", "city university of applied sciences bremen"),
        }

        stop = {"university", "applied", "sciences", "school", "technische", "technical", "of", "and", "the", "für", "zu", "in", "am"}
        for uni in universities.values():
            pats = aliases.get(uni.university_id)
            tokens = [t for t in re.split(r"[^a-z0-9äöüß]+", uni.name.lower()) if len(t) > 2 and t not in stop]
            eng = 0
            ger = 0
            for c in courses:
                acad = c.university_name.lower()
                if not acad:
                    continue
                matched = any(p in acad for p in pats) if pats else (len(tokens) >= 2 and all(t in acad for t in tokens))
                if matched:
                    langs = c.teaching_language.lower()
                    if "english" in langs:
                        eng += 1
                    if "german" in langs or "deutsch" in langs:
                        ger += 1
            uni.english_program_count = eng
            uni.german_program_count = ger

    def _collect_from_daad_api(
        self,
        api_url: str,
        max_courses: int,
        courses: list[CourseRecord],
        rag_docs: list[RagDocument],
        errors: list[str],
    ) -> None:
        """Query DAAD International Programmes JSON API separately for Bachelor & Master across all disciplines."""
        import json

        batch_size = 250
        collected: list[CourseRecord] = []
        seen_ids: set[str] = set()

        for degree_code, degree_label in [(1, "Bachelor"), (2, "Master")]:
            offset = 0
            while len(collected) < max_courses:
                query_url = f"{api_url}?degree%5B%5D={degree_code}&limit={batch_size}&offset={offset}"
                res = self.http.get(query_url)
                if not res.ok:
                    errors.append(f"[{self.bot_name}] {query_url}: {res.error or res.status_code}")
                    break

                try:
                    payload = json.loads(res.text)
                except ValueError as exc:
                    errors.append(f"[{self.bot_name}] Invalid JSON from DAAD API: {exc}")
                    break

                items = payload.get("courses") or []
                if not items:
                    break

                for item in items:
                    if len(collected) >= max_courses:
                        break
                    cid = f"daad_{item.get('id', len(collected))}"
                    if cid in seen_ids:
                        continue
                    seen_ids.add(cid)

                    title = (item.get("courseName") or "").strip()
                    if not title:
                        continue

                    langs = item.get("languages") or []
                    lang_str = ", ".join(langs) if isinstance(langs, list) and langs else "English/German"
                    rel_link = item.get("link") or ""
                    official_url = urljoin("https://www2.daad.de", rel_link) if rel_link else api_url

                    collected.append(
                        CourseRecord(
                            course_id=cid,
                            university_name=(item.get("academy") or "").strip(),
                            program_title=title,
                            degree_level=degree_label,
                            teaching_language=lang_str,
                            field_of_study=(item.get("subject") or "").strip(),
                            tuition_note=(item.get("tuitionFees") or "Verify program page").strip(),
                            intake_semesters=(item.get("beginning") or "Winter / Summer").strip(),
                            deadline_summary=re.sub(r"<[^>]+>", " ", str(item.get("applicationDeadline") or "")).strip()[:200],
                            eligibility_summary=(
                                f"City: {item.get('city', '')}; Duration: {item.get('programmeDuration', '')}; "
                                f"EN: {item.get('languageLevelEnglish', '')}; DE: {item.get('languageLevelGerman', '')}"
                            ).strip(),
                            official_url=official_url,
                            source_url=api_url,
                        )
                    )

                if len(items) < batch_size:
                    break
                offset += batch_size

        courses.extend(collected)
        if collected:
            print(f"[university_bot] DAAD API collected {len(collected)} Bachelor/Master courses across all disciplines.", flush=True)
            # Chunk catalog by discipline/subject for clean RAG retrieval without truncating
            by_subject: dict[str, list[str]] = {}
            for c in collected:
                subj = c.field_of_study or "General"
                by_subject.setdefault(subj, []).append(
                    f"{c.program_title} | {c.university_name} | {c.degree_level} | {c.teaching_language} | {c.tuition_note} | {c.deadline_summary}"
                )
            for idx, (subj, lines) in enumerate(by_subject.items()):
                slug = re.sub(r"[^a-z0-9]+", "_", subj.lower()).strip("_")[:40]
                rag_docs.append(
                    self.build_rag_doc(
                        doc_id=f"daad_api::subject_{idx}_{slug}",
                        bot_name=self.bot_name,
                        domain="courses",
                        title=f"DAAD Programmes — {subj}",
                        content="\n".join(lines),
                        source_url=api_url,
                        metadata={"source_name": "DAAD International Programmes API", "subject": subj, "count": len(lines)},
                    )
                )

    @staticmethod
    def _infer_federal_state(city: str) -> str:
        """Map common German university cities to their federal state."""
        c = city.lower().strip()
        city_map = {
            "berlin": "Berlin",
            "munich": "Bavaria",
            "münchen": "Bavaria",
            "nuremberg": "Bavaria",
            "aschaffenburg": "Bavaria",
            "neuendettelsau": "Bavaria",
            "eichstätt": "Bavaria",
            "ingolstadt": "Bavaria",
            "cologne": "North Rhine-Westphalia",
            "köln": "North Rhine-Westphalia",
            "koeln": "North Rhine-Westphalia",
            "düsseldorf": "North Rhine-Westphalia",
            "duesseldorf": "North Rhine-Westphalia",
            "dortmund": "North Rhine-Westphalia",
            "bochum": "North Rhine-Westphalia",
            "bielefeld": "North Rhine-Westphalia",
            "münster": "North Rhine-Westphalia",
            "muenster": "North Rhine-Westphalia",
            "paderborn": "North Rhine-Westphalia",
            "detmold": "North Rhine-Westphalia",
            "bonn": "North Rhine-Westphalia",
            "sankt augustin": "North Rhine-Westphalia",
            "hamburg": "Hamburg",
            "bremen": "Bremen",
            "bremerhaven": "Bremen",
            "freiburg": "Baden-Württemberg",
            "esslingen": "Baden-Württemberg",
            "heidelberg": "Baden-Württemberg",
            "stuttgart": "Baden-Württemberg",
            "karlsruhe": "Baden-Württemberg",
            "dresden": "Saxony",
            "leipzig": "Saxony",
            "chemnitz": "Saxony",
            "weimar": "Thuringia",
            "jena": "Thuringia",
            "erfurt": "Thuringia",
            "halle": "Saxony-Anhalt",
            "köthen": "Saxony-Anhalt",
            "dessau": "Saxony-Anhalt",
            "braunschweig": "Lower Saxony",
            "clausthal": "Lower Saxony",
            "hannover": "Lower Saxony",
            "göttingen": "Lower Saxony",
            "flensburg": "Schleswig-Holstein",
            "kiel": "Schleswig-Holstein",
            "frankfurt (oder)": "Brandenburg",
            "cottbus": "Brandenburg",
            "brandenburg": "Brandenburg",
            "eberswalde": "Brandenburg",
            "elstal": "Brandenburg",
            "mainz": "Rhineland-Palatinate",
            "trier": "Rhineland-Palatinate",
            "fulda": "Hesse",
            "frankfurt": "Hesse",
            "ewersbach": "Hesse",
        }
        for key, state in city_map.items():
            if key in c:
                return state
        return ""

    def _collect_from_official_portal(
        self,
        url: str,
        source_name: str,
        courses: list[CourseRecord],
        rag_docs: list[RagDocument],
        errors: list[str],
    ) -> None:
        """Scrape official DAAD / Hochschulkompass / uni-assist pages for courses and eligibility facts."""
        res = self.http.get(url)
        if not res.ok:
            errors.append(f"[{self.bot_name}] {url}: {res.error or res.status_code}")
            return

        title, clean_text = html_to_clean_text(res.text)
        if clean_text:
            rag_docs.append(
                self.build_rag_doc(
                    doc_id=f"course_portal::{re.sub(r'[^a-z0-9]+', '_', source_name.lower()).strip('_')}",
                    bot_name=self.bot_name,
                    domain="courses",
                    title=title or source_name,
                    content=clean_text[:8000],
                    source_url=res.url,
                    metadata={"source_name": source_name, "country": "Germany"},
                )
            )

        courses.extend(self.parse_course_listings(res.text, res.url))

    @staticmethod
    def parse_course_listings(html: str, source_url: str) -> list[CourseRecord]:
        """Extract course cards when present on static/SSR DAAD or Hochschulkompass pages."""
        soup = BeautifulSoup(html, "html.parser")
        extracted: list[CourseRecord] = []
        for idx, item in enumerate(soup.select(".c-ad-carousel__item, .result-item, article, .course-item")[:50]):
            heading = item.find(["h2", "h3", "h4"])
            if not heading:
                continue
            title = heading.get_text(" ", strip=True)
            block_text = " ".join(item.get_text(" ", strip=True).split())
            if len(title) < 4:
                continue

            degree = "Master" if re.search(r"\bmaster|m\.sc|m\.a\b", block_text, re.I) else (
                "Bachelor" if re.search(r"\bbachelor|b\.sc|b\.a\b", block_text, re.I) else "Bachelor/Master"
            )
            lang = "English" if "english" in block_text.lower() else (
                "German" if "german" in block_text.lower() or "deutsch" in block_text.lower() else "English/German"
            )
            link_tag = item.find("a", href=True)
            official_url = urljoin(source_url, link_tag["href"]) if link_tag else source_url

            extracted.append(
                CourseRecord(
                    course_id=f"course_{idx}_{re.sub(r'[^a-z0-9]+', '_', title.lower())[:32]}",
                    university_name="",
                    program_title=title,
                    degree_level=degree,
                    teaching_language=lang,
                    field_of_study="",
                    tuition_note="",
                    intake_semesters="Winter / Summer (verify program page)",
                    deadline_summary="",
                    eligibility_summary=block_text[:300],
                    official_url=official_url,
                    source_url=source_url,
                )
            )
        return extracted

    @staticmethod
    def _format_uni_rag_summary(uni: UniversityRecord, extra_official_text: str) -> str:
        """Build a factual, citation-backed RAG text summary for a university."""
        lines = [
            f"University: {uni.name}",
            f"Location: {uni.city} ({uni.federal_state})".strip(),
            f"Type / Ownership: {uni.institution_type}, {uni.ownership}",
            f"English-taught programs: {uni.english_program_count}; German-taught programs: {uni.german_program_count}",
            f"EU Tuition-Free: {uni.tuition_free_eu}; Non-EU Tuition Note: {uni.non_eu_tuition_eur}",
            f"Application Route: {uni.application_route}",
            f"Official Website: {uni.official_url or uni.source_url}",
        ]
        if extra_official_text:
            lines.append("\nOfficial Admissions Summary:\n" + extra_official_text)
        return "\n".join(lines)
