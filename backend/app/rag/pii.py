"""PII detection and redaction for BR-016 (Zero PII to External AI / Vector DB)."""

from __future__ import annotations

import re
from dataclasses import dataclass

_PII_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    # Pakistani CNIC: 12345-1234567-1 (standard dashed format)
    ("CNIC", re.compile(r"\b\d{5}-\d{7}-\d\b"), "[REDACTED_CNIC]"),
    # Pakistani CNIC without dashes when preceded by cnic/id context or 13 digits starting with 1-9
    (
        "CNIC",
        re.compile(r"(?i)\b(?:cnic|nic|national\s+id)\s*[:#=-]?\s*\d{13}\b"),
        "CNIC [REDACTED_CNIC]",
    ),
    # Email addresses
    (
        "EMAIL",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "[REDACTED_EMAIL]",
    ),
    # IBAN (e.g. Pakistan PKxx..., Germany DExx...)
    (
        "IBAN",
        re.compile(r"\b(?:PK|DE)\d{2}[A-Z0-9]{16,24}\b", re.IGNORECASE),
        "[REDACTED_IBAN]",
    ),
    # Pakistani / International phone numbers (+92..., 0092..., 03XX-XXXXXXX)
    (
        "PHONE",
        re.compile(r"(?<!\w)(?:\+92|0092|03\d{2})[-\s]?\d{3}[-\s]?\d{4,7}\b"),
        "[REDACTED_PHONE]",
    ),
    # Generic international phone numbers with country code (+XX...)
    (
        "PHONE",
        re.compile(r"(?<!\w)\+\d{1,3}[-\s]?\d{2,4}[-\s]?\d{3,4}[-\s]?\d{3,4}\b"),
        "[REDACTED_PHONE]",
    ),
    # Passport numbers: explicit label OR standard 2-letter + 7-digit Pakistani passport format
    (
        "PASSPORT",
        re.compile(r"(?i)\bpassport\s*(?:no\.?|number|#|:)?\s*[A-Z]{1,2}\d{6,8}\b"),
        "passport [REDACTED_PASSPORT]",
    ),
    (
        "PASSPORT",
        re.compile(r"\b[A-Z]{2}\d{7}\b"),
        "[REDACTED_PASSPORT]",
    ),
    # Date of birth when explicitly labeled
    (
        "DOB",
        re.compile(r"(?i)\b(?:dob|date\s+of\s+birth|born\s+on)\s*[:=-]?\s*\d{1,4}[-/]\d{1,2}[-/]\d{1,4}\b"),
        "DOB [REDACTED_DOB]",
    ),
)


@dataclass(frozen=True)
class PiiRedactionResult:
    """Result of stripping PII from a user query."""

    sanitized_text: str
    pii_redacted: bool
    redacted_types: list[str]


def strip_pii(text: str) -> PiiRedactionResult:
    """Strip detected PII from user text before embedding, retrieval, or LLM synthesis."""
    if not text:
        return PiiRedactionResult(sanitized_text="", pii_redacted=False, redacted_types=[])

    sanitized = text
    found_types: list[str] = []

    for pii_type, pattern, replacement in _PII_PATTERNS:
        new_text, count = pattern.subn(replacement, sanitized)
        if count > 0:
            sanitized = new_text
            if pii_type not in found_types:
                found_types.append(pii_type)

    return PiiRedactionResult(
        sanitized_text=sanitized.strip(),
        pii_redacted=bool(found_types),
        redacted_types=found_types,
    )
