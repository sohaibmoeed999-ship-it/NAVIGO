"""Domain safety guards for BR-001 (No APS Pakistan) and BR-003/BR-014 (Verification Required)."""

from __future__ import annotations

import re

from backend.app.rag.schemas import RetrievedChunk

OFFICIAL_MISSIONS_URL = "https://pakistan.diplo.de/pk-en"
OFFICIAL_KARACHI_CG_URL = "https://pakistan.diplo.de/pk-en/vertretungen/generalkonsulat1"
OFFICIAL_HONORARY_CONSULS_URL = "https://pakistan.diplo.de/pk-en/vertretungen/honorarkonsuln"
OFFICIAL_CONSULAR_PORTAL_URL = "https://digital.diplo.de/studium"

APS_PAKISTAN_DISCLOSURE = (
    "Important (BR-001): Pakistan does not have an APS (Akademische Prüfstelle) office, "
    "and APS certification is NOT required for Pakistani applicants applying to German universities "
    "or student visas. Any APS deadlines on university pages apply only to countries with an APS "
    "office (such as China, India, Mongolia, or Vietnam)."
)

QUETTA_VERIFICATION_WARNING = (
    "Verification Required: Details for the German Honorary Consul Quetta (service list, fees, "
    "and active telephone number) are currently unconfirmed. For student visa applications and "
    "blocked-account (Sperrkonto) attestations, please contact the supervising German Consulate "
    f"General Karachi ({OFFICIAL_KARACHI_CG_URL})."
)

GENERIC_VERIFICATION_WARNING = (
    "Verification Required: One or more retrieved sources carry an unverified or "
    "Verification Required status. Please confirm current fees and procedures directly on the "
    f"official German Missions Pakistan portal ({OFFICIAL_MISSIONS_URL})."
)

UNCERTAINTY_FALLBACK_MESSAGE = (
    "I could not find sufficiently relevant verified evidence in the NAVIGO knowledge base to "
    "answer this question reliably. Rather than guessing, please consult the official German "
    f"Missions Pakistan portal ({OFFICIAL_MISSIONS_URL}) or the Consular Services Portal "
    f"({OFFICIAL_CONSULAR_PORTAL_URL})."
)

_APS_QUERY_RE = re.compile(r"\baps\b|akademische\s+pr[üu]fstelle", re.IGNORECASE)
_QUETTA_RE = re.compile(r"\bquetta\b|DE-PAK-QUETTA-HC", re.IGNORECASE)
_VERIFICATION_REQ_RE = re.compile(r"verification\s+required|unverified", re.IGNORECASE)

# Patterns that would falsely imply APS is required in/for Pakistan
_FALSE_APS_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)\b(?:pakistan|pakistani\s+(?:students?|applicants?))\b[^.?!]*\brequire[sd]?\s+aps\b"),
    re.compile(r"(?i)\baps\b[^.?!]*\bis\s+required\s+(?:in|for)\s+pakistan\b"),
    re.compile(r"(?i)\bapply\s+for\s+aps\s+in\s+pakistan\b"),
    re.compile(r"(?i)\baps\s+pakistan\b"),
)


def is_aps_query(query_text: str) -> bool:
    """Return True if the user query mentions APS / Akademische Prüfstelle."""
    return bool(_APS_QUERY_RE.search(query_text))


def chunk_mentions_aps(chunk: RetrievedChunk) -> bool:
    """Return True if a chunk's content mentions APS."""
    return bool(_APS_QUERY_RE.search(chunk.content))


def chunk_requires_verification(chunk: RetrievedChunk) -> bool:
    """Return True if a chunk is flagged Verification Required or Unverified."""
    if _VERIFICATION_REQ_RE.search(chunk.verification_status):
        return True
    meta_status = str(chunk.metadata.get("verification_status", ""))
    if _VERIFICATION_REQ_RE.search(meta_status):
        return True
    if _VERIFICATION_REQ_RE.search(chunk.content):
        return True
    if chunk.metadata.get("office_id") == "DE-PAK-QUETTA-HC":
        return True
    return False


def collect_verification_warnings(
    query_text: str,
    chunks: list[RetrievedChunk],
) -> tuple[list[str], bool]:
    """Evaluate retrieved chunks and query for Verification Required warnings (FR-AI-002)."""
    warnings: list[str] = []
    verification_required = False

    mentions_quetta = bool(_QUETTA_RE.search(query_text)) or any(
        _QUETTA_RE.search(ch.content)
        or _QUETTA_RE.search(ch.title)
        or ch.metadata.get("office_id") == "DE-PAK-QUETTA-HC"
        for ch in chunks
    )

    any_flagged = any(chunk_requires_verification(ch) for ch in chunks)

    if any_flagged or mentions_quetta:
        verification_required = True
        if mentions_quetta:
            warnings.append(QUETTA_VERIFICATION_WARNING)
        else:
            warnings.append(GENERIC_VERIFICATION_WARNING)

    return warnings, verification_required


def sanitize_aps_claims(answer: str, query_text: str, chunks: list[RetrievedChunk]) -> str:
    """Enforce BR-001: never present APS Pakistan as a requirement; clarify if APS is mentioned."""
    cleaned = answer
    for pat in _FALSE_APS_PATTERNS:
        cleaned = pat.sub(
            "Pakistani applicants do not require APS certification (Pakistan has no APS office)",
            cleaned,
        )

    needs_aps_clarification = is_aps_query(query_text) or any(chunk_mentions_aps(ch) for ch in chunks)
    if needs_aps_clarification and "Pakistan does not have an APS" not in cleaned:
        cleaned = f"{APS_PAKISTAN_DISCLOSURE}\n\n{cleaned}" if cleaned else APS_PAKISTAN_DISCLOSURE

    return cleaned
