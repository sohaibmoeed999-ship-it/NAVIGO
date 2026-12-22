"""Pydantic v2 request and response schemas for NAVIGO API (/api/v1)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


# --- Auth & Profile ---


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)


class VerifyOtpRequest(BaseModel):
    email: EmailStr
    otp_code: str = Field(min_length=6, max_length=6)


class ResendOtpRequest(BaseModel):
    email: EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp_code: str = Field(min_length=6, max_length=6)
    new_password: str = Field(min_length=8, max_length=128)


class OnboardRequest(BaseModel):
    province: str = Field(min_length=2, max_length=64)
    city: str | None = Field(default=None, max_length=64)
    qualification: str = Field(min_length=2, max_length=64)
    target_degree: str = Field(default="Master", max_length=32)
    grading_scale: str = Field(default="pk_pct", max_length=32)
    obtained_grade: float | None = None
    target_intake: str = Field(default="Winter", max_length=32)


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    province: str | None = Field(default=None, max_length=64)
    city: str | None = Field(default=None, max_length=64)
    qualification: str | None = Field(default=None, max_length=64)
    target_degree: str | None = Field(default=None, max_length=32)
    grading_scale: str | None = Field(default=None, max_length=32)
    obtained_grade: float | None = None
    target_intake: str | None = Field(default=None, max_length=32)


class DeleteAccountRequest(BaseModel):
    password: str


# --- Shortlist ---


class ShortlistAddRequest(BaseModel):
    university_id: str | None = None
    course_id: str | None = None
    notes: str | None = None


class CompareRequest(BaseModel):
    course_ids: list[str] = Field(default_factory=list, max_length=4)
    university_ids: list[str] = Field(default_factory=list, max_length=4)


# --- Calculators ---


class BavarianGradeRequest(BaseModel):
    obtained_grade: float
    max_grade: float
    min_passing_grade: float


class SperrkontoRequest(BaseModel):
    duration_months: int = Field(default=12, ge=1, le=12)
    monthly_scholarship_eur: float = Field(default=0.0, ge=0.0)
    scholarship_qualifies_for_visa: bool = False


# --- Journey & Checklist ---


class ChecklistUpdateRequest(BaseModel):
    status: str


# --- Document Vault ---


class VaultStatusUpdateRequest(BaseModel):
    status: str


# --- RAG ---


class RagQueryRequest(BaseModel):
    query_text: str = Field(min_length=2, max_length=2000)
    domain_filter: str | None = None
    top_k: int = Field(default=5, ge=1, le=15)


# --- Admin ---


class RegulatoryValueUpdateRequest(BaseModel):
    key: str
    value: str
    unit: str | None = None
    effective_from: str
    source_url: str
    verification_status: str = "Verified"
    notes: str | None = None
