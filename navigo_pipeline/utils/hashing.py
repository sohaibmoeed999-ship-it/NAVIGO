"""Deterministic content hashing for change detection and RAG deduplication."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def normalize_text_for_hash(text: str) -> str:
    """Collapse variable whitespace so cosmetic spacing changes do not trigger re-indexing."""
    return " ".join(text.split()).strip()


def compute_content_hash(content: str, metadata: dict[str, Any] | None = None) -> str:
    """Return SHA-256 hex digest of normalized content and optional structured metadata."""
    normalized = normalize_text_for_hash(content)
    payload = {
        "content": normalized,
        "metadata": metadata or {},
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
