"""Typed data models for the Navigo scraping and RAG pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class UniversityRecord:
    """Normalized factual record for a German university."""

    university_id: str
    name: str
    city: str
    federal_state: str
    institution_type: str
    ownership: str
    tuition_free_eu: bool
    non_eu_tuition_eur: str
    semester_fee_eur: str
    english_program_count: int
    german_program_count: int
    supports_bachelor: bool
    supports_master: bool
    deutschlandstipendium_available: bool
    application_route: str
    official_url: str
    source_url: str
    last_verified_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        """Serialize record to dictionary for Excel/DB export."""
        return asdict(self)


@dataclass
class CourseRecord:
    """Normalized degree program entry (Bachelor's or Master's)."""

    course_id: str
    university_name: str
    program_title: str
    degree_level: str  # Bachelor | Master
    teaching_language: str  # English | German | Bilingual
    field_of_study: str
    tuition_note: str
    intake_semesters: str
    deadline_summary: str
    eligibility_summary: str
    official_url: str
    source_url: str
    last_verified_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        """Serialize record to dictionary."""
        return asdict(self)


@dataclass
class ScholarshipRecord:
    """Normalized German government, university, or Pakistan HEC scholarship."""

    scholarship_id: str
    title: str
    provider: str
    country_source: str  # Germany | Pakistan | Joint_Germany_Pakistan
    eligible_degrees: str  # Bachelor | Master | PhD
    monthly_stipend_eur: str
    covers_health_insurance: bool
    reduces_blocked_account: bool
    application_window: str
    eligibility_summary: str
    status: str  # Open | Seasonal | PhD_Only_Note | Check_Portal
    official_url: str
    source_url: str
    last_verified_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        """Serialize record to dictionary."""
        return asdict(self)


@dataclass
class VisaRuleRecord:
    """Structured German student visa rule or requirement for Pakistan."""

    rule_id: str
    topic: str
    jurisdiction: str  # Islamabad | Karachi | All_Pakistan | Germany
    requirement_summary: str
    required_documents: str
    financial_threshold_eur: str
    processing_notes: str
    official_url: str
    source_url: str
    last_verified_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        """Serialize record to dictionary."""
        return asdict(self)


@dataclass
class PakistanDocumentRecord:
    """Pakistan-side document, attestation, health, or police clearance institution."""

    doc_id: str
    document_name: str
    institution_name: str
    category: str  # Degree_Attestation | School_Attestation | Apostille | Police_Clearance | Health_Medical
    province_scope: str  # Federal | Punjab | Sindh | KP | Balochistan | ICT
    online_portal_url: str
    process_steps: str
    estimated_timeline: str
    validity_notes: str
    source_url: str
    last_verified_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        """Serialize record to dictionary."""
        return asdict(self)


@dataclass
class RagDocument:
    """Canonical text document ready for hash-diffing, chunking, and Vector DB upsert."""

    doc_id: str
    bot_name: str
    domain: str  # universities | courses | scholarships | visa_rules | pakistan_docs
    title: str
    content: str
    source_url: str
    metadata: dict[str, Any] = field(default_factory=dict)
    content_hash: str = ""
    scraped_at: str = field(default_factory=utc_now_iso)


@dataclass
class BotOutput:
    """Standardized output returned by each scraper bot."""

    bot_name: str
    sheet_records: dict[str, list[dict[str, Any]]]
    rag_documents: list[RagDocument]
    errors: list[str] = field(default_factory=list)
