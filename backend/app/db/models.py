"""SQLAlchemy 2.0 ORM models for NAVIGO.

Covers all 18 core entities across authentication, academic discovery,
Pakistan-Germany document/visa rules, personalized journeys, document vault,
versioned regulatory values, and audit logging. Compatible with both SQLite
and PostgreSQL.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Base class for all NAVIGO ORM models."""


# ---------------------------------------------------------------------------
# 1. Authentication & User Profile
# ---------------------------------------------------------------------------


class User(Base):
    """Core user account (`STUDENT` or `ADMIN`)."""

    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role: Mapped[str] = mapped_column(String(20), default="STUDENT", nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    profile: Mapped[Optional[UserProfile]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    auth_tokens: Mapped[list[AuthToken]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    shortlists: Mapped[list[UserShortlist]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    journey: Mapped[Optional[UserJourney]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    documents: Mapped[list[UserDocument]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserProfile(Base):
    """Student academic background and auto-assigned German mission jurisdiction."""

    __tablename__ = "user_profiles"

    profile_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.user_id", ondelete="CASCADE"), unique=True, nullable=False
    )
    province: Mapped[str] = mapped_column(String(100), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    qualification: Mapped[str] = mapped_column(String(50), nullable=False)  # HSSC | A_LEVELS | BACHELOR | MASTER
    target_degree: Mapped[str] = mapped_column(String(30), nullable=False)  # Bachelor | Master
    grading_scale: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    grade_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    target_intake: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    mission_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("missions_pk.mission_id", ondelete="SET NULL"), nullable=True
    )
    honorary_consul_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="profile")
    mission: Mapped[Optional[MissionPK]] = relationship()


class AuthToken(Base):
    """Stores 10-min OTP hashes and last-3 password history hashes."""

    __tablename__ = "auth_tokens"

    token_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.user_id", ondelete="CASCADE"), index=True, nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    token_type: Mapped[str] = mapped_column(String(30), nullable=False)  # OTP | RESET_OTP | PWD_HISTORY
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped[User] = relationship(back_populates="auth_tokens")


# ---------------------------------------------------------------------------
# 2. German Universities, Courses, Admissions & Scholarships
# ---------------------------------------------------------------------------


class University(Base):
    """Ranked German university catalogue (Top 50+ baseline)."""

    __tablename__ = "universities"

    university_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    city: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    federal_state: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    institution_type: Mapped[str] = mapped_column(String(100), nullable=False)
    ownership: Mapped[str] = mapped_column(String(50), nullable=False)
    tuition_free_eu: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    non_eu_tuition_eur: Mapped[str] = mapped_column(String(255), default="0", nullable=False)
    semester_fee_eur: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    english_program_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    german_program_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    supports_bachelor: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    supports_master: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    deutschlandstipendium_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    application_route: Mapped[str] = mapped_column(String(255), nullable=False)
    ranking_basis: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(64), default="Verified", nullable=False)
    last_verified_at: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    courses: Mapped[list[Course]] = relationship(back_populates="university")


class Course(Base):
    """Degree programme catalogue (Bachelor's & Master's)."""

    __tablename__ = "courses"

    course_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    university_id: Mapped[Optional[str]] = mapped_column(
        String(100), ForeignKey("universities.university_id", ondelete="SET NULL"), index=True, nullable=True
    )
    university_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    program_title: Mapped[str] = mapped_column(String(500), index=True, nullable=False)
    degree_level: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    teaching_language: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    field_of_study: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    tuition_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    intake_semesters: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    deadline_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    eligibility_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    last_verified_at: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    university: Mapped[Optional[University]] = relationship(back_populates="courses")
    admission_reqs: Mapped[list[AdmissionReq]] = relationship(
        back_populates="course", cascade="all, delete-orphan"
    )


class AdmissionReq(Base):
    """Programme-specific entry prerequisites."""

    __tablename__ = "admission_reqs"

    req_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    course_id: Mapped[str] = mapped_column(
        String(120), ForeignKey("courses.course_id", ondelete="CASCADE"), index=True, nullable=False
    )
    min_grade_german: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    language_cefr: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    uni_assist_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    course: Mapped[Course] = relationship(back_populates="admission_reqs")


class UserShortlist(Base):
    """Student shortlist of universities and courses for side-by-side comparison."""

    __tablename__ = "user_shortlists"
    __table_args__ = (Index("ix_user_shortlists_user_uni", "user_id", "university_id"),)

    shortlist_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.user_id", ondelete="CASCADE"), index=True, nullable=False
    )
    university_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("universities.university_id", ondelete="CASCADE"), nullable=False
    )
    course_id: Mapped[Optional[str]] = mapped_column(
        String(120), ForeignKey("courses.course_id", ondelete="CASCADE"), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped[User] = relationship(back_populates="shortlists")
    university: Mapped[University] = relationship()
    course: Mapped[Optional[Course]] = relationship()


class Scholarship(Base):
    """German & Pakistani scholarships with visa financial-proof classification (BR-007)."""

    __tablename__ = "scholarships"

    scholarship_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    provider: Mapped[str] = mapped_column(String(255), nullable=False)
    country_source: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    eligible_degrees: Mapped[str] = mapped_column(String(120), nullable=False)
    monthly_stipend_eur: Mapped[str] = mapped_column(String(120), nullable=False)
    covers_health_insurance: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reduces_blocked_account: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    qualifies_for_visa_proof: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    application_window: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    eligibility_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="Check_Portal", nullable=False)
    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    last_verified_at: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)


# ---------------------------------------------------------------------------
# 3. Regulatory Values, German Missions, Visa Rules & Pakistan Authorities
# ---------------------------------------------------------------------------


class RegulatoryValue(Base):
    """Versioned statutory fees & financial thresholds (BR-011)."""

    __tablename__ = "regulatory_values"

    reg_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    reg_key: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    numeric_value: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)  # EUR | PKR
    effective_from: Mapped[str] = mapped_column(String(32), nullable=False)
    effective_to: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(64), default="Verified", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class MissionPK(Base):
    """German Embassy Islamabad, Consulate General Karachi & Honorary Consuls."""

    __tablename__ = "missions_pk"

    mission_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    office_name: Mapped[str] = mapped_column(String(255), nullable=False)
    office_type: Mapped[str] = mapped_column(String(100), nullable=False)
    head_of_mission: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    province: Mapped[str] = mapped_column(String(100), nullable=False)
    jurisdiction: Mapped[str] = mapped_column(Text, nullable=False)
    supervising_mission: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    telephone: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    emergency_phone: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    opening_hours: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    student_visa_supported: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    blocked_account_attestation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    certified_study_copies: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(255), default="Officially listed", nullable=False)
    last_verified_at: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)


class VisaRule(Base):
    """German student visa rules & consular portal requirements for Pakistan."""

    __tablename__ = "visa_rules"

    rule_id: Mapped[str] = mapped_column(String(120), primary_key=True)
    mission_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("missions_pk.mission_id", ondelete="SET NULL"), nullable=True
    )
    reg_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("regulatory_values.reg_id", ondelete="SET NULL"), nullable=True
    )
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    jurisdiction: Mapped[str] = mapped_column(String(120), nullable=False)
    requirement_summary: Mapped[str] = mapped_column(Text, nullable=False)
    required_documents: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    financial_threshold_eur: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    processing_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    effective_from: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(64), default="Verified", nullable=False)
    last_verified_at: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)


class PKAuthority(Base):
    """Pakistani document & attestation authorities (BISE, IBCC, HEC, MOFA, NADRA, Police)."""

    __tablename__ = "pk_authorities"

    authority_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    province_scope: Mapped[str] = mapped_column(String(150), nullable=False)
    online_portal_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(64), default="Verified", nullable=False)

    procedures: Mapped[list[DocProcedure]] = relationship(back_populates="authority")


class DocProcedure(Base):
    """Conditional Pakistan-Germany document workflow procedures (BR-004, BR-006)."""

    __tablename__ = "doc_procedures"

    proc_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    authority_id: Mapped[Optional[str]] = mapped_column(
        String(100), ForeignKey("pk_authorities.authority_id", ondelete="SET NULL"), nullable=True
    )
    reg_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("regulatory_values.reg_id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    qualification_scope: Mapped[str] = mapped_column(String(120), nullable=False)
    milestone_no: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    steps_json: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    process_steps: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_conditional: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    condition_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    estimated_timeline: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    validity_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    online_portal_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    last_verified_at: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    authority: Mapped[Optional[PKAuthority]] = relationship(back_populates="procedures")
    regulatory_value: Mapped[Optional[RegulatoryValue]] = relationship()


class ProcedureDep(Base):
    """Acyclic dependency edges between procedures (BR-005 HARD_BLOCKING / SOFT)."""

    __tablename__ = "procedure_deps"

    dep_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    proc_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("doc_procedures.proc_id", ondelete="CASCADE"), index=True, nullable=False
    )
    prereq_proc_id: Mapped[str] = mapped_column(
        String(100), ForeignKey("doc_procedures.proc_id", ondelete="CASCADE"), index=True, nullable=False
    )
    dependency_type: Mapped[str] = mapped_column(String(30), default="HARD_BLOCKING", nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


# ---------------------------------------------------------------------------
# 4. Personalized Student Journey, Checklist & Document Vault
# ---------------------------------------------------------------------------


class UserJourney(Base):
    """Student's active 4-milestone relocation plan."""

    __tablename__ = "user_journeys"

    journey_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.user_id", ondelete="CASCADE"), unique=True, nullable=False
    )
    active_milestone: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    completion_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="journey")
    items: Mapped[list[ChecklistItem]] = relationship(
        back_populates="journey", cascade="all, delete-orphan"
    )


class ChecklistItem(Base):
    """Personalized checklist item linked to a procedure and milestone (1..4)."""

    __tablename__ = "checklist_items"

    item_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    journey_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_journeys.journey_id", ondelete="CASCADE"), index=True, nullable=False
    )
    proc_id: Mapped[Optional[str]] = mapped_column(
        String(100), ForeignKey("doc_procedures.proc_id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    milestone_no: Mapped[int] = mapped_column(Integer, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_conditional: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    journey: Mapped[UserJourney] = relationship(back_populates="items")
    procedure: Mapped[Optional[DocProcedure]] = relationship()


class UserDocument(Base):
    """Encrypted personal document vault metadata (BR-016)."""

    __tablename__ = "user_documents"

    doc_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.user_id", ondelete="CASCADE"), index=True, nullable=False
    )
    doc_category: Mapped[str] = mapped_column(String(100), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    standardized_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    s3_key: Mapped[str] = mapped_column(String(500), nullable=False)
    readiness_status: Mapped[str] = mapped_column(String(40), default="UPLOADED", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped[User] = relationship(back_populates="documents")


# ---------------------------------------------------------------------------
# 5. Audit Log
# ---------------------------------------------------------------------------


class AuditLog(Base):
    """Security & administrative audit trail."""

    __tablename__ = "audit_log"

    audit_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.user_id", ondelete="SET NULL"), index=True, nullable=True
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    target_entity: Mapped[str] = mapped_column(String(100), nullable=False)
    target_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    details_json: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
