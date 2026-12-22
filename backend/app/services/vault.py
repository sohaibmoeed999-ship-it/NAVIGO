"""Encrypted Student Document Vault Service (FR-VLT-001, FR-VLT-002, BR-016)."""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from backend.app.services.config import get_settings


ALLOWED_DOC_CATEGORIES = {
    "PASSPORT",
    "CNIC",
    "FRC",
    "HSSC",
    "DEGREE",
    "TRANSCRIPT",
    "SPERRKONTO",
    "ADMISSION_LETTER",
    "OTHER",
}

ALLOWED_READINESS_STATUSES = {
    "NOT_UPLOADED",
    "UPLOADED",
    "READY_FOR_PORTAL",
    "EXPIRED",
}


def detect_mime_from_magic_bytes(data: bytes) -> tuple[str, str] | None:
    """Validate allowed file types via magic bytes: PDF, PNG, JPEG."""
    if data.startswith(b"%PDF-"):
        return "application/pdf", "pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", "jpg"
    return None


def _derive_aes_key() -> bytes:
    master = get_settings().VAULT_MASTER_KEY.encode("utf-8")
    return hashlib.sha256(master).digest()


def encrypt_bytes(plaintext: bytes) -> bytes:
    """Encrypt bytes using AES-256-GCM (12-byte random nonce + ciphertext + 16-byte tag)."""
    key = _derive_aes_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext, None)
    return nonce + ciphertext


def decrypt_bytes(blob: bytes) -> bytes:
    """Decrypt AES-256-GCM blob."""
    if len(blob) < 28:
        raise ValueError("Corrupted encrypted vault object.")
    key = _derive_aes_key()
    aesgcm = AESGCM(key)
    nonce = blob[:12]
    ciphertext = blob[12:]
    return aesgcm.decrypt(nonce, ciphertext, None)


def sanitize_name_part(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "", (value or "").strip())
    return cleaned or "Student"


def build_standardized_filename(
    full_name: str,
    doc_category: str,
    seq: int,
    ext: str,
) -> str:
    """Format standardized name: LastName_FirstName_<Category>_<seq>.<ext>."""
    parts = [p for p in (full_name or "").strip().split() if p]
    if len(parts) >= 2:
        first_name = sanitize_name_part(parts[0])
        last_name = sanitize_name_part(parts[-1])
    elif len(parts) == 1:
        first_name = sanitize_name_part(parts[0])
        last_name = "Student"
    else:
        first_name = "Student"
        last_name = "User"
    return f"{last_name}_{first_name}_{doc_category}_{seq}.{ext}"


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def save_encrypted_vault_object(user_id: str | int, storage_key: str, plaintext: bytes) -> Path:
    """Encrypt and write vault object to local AES-256 encrypted storage."""
    base_dir = Path(get_settings().VAULT_STORAGE_DIR)
    user_dir = base_dir / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    target = user_dir / f"{storage_key}.enc"
    target.write_bytes(encrypt_bytes(plaintext))
    return target


def read_encrypted_vault_object(user_id: str | int, storage_key: str) -> bytes:
    """Read and decrypt vault object."""
    base_dir = Path(get_settings().VAULT_STORAGE_DIR)
    target = base_dir / str(user_id) / f"{storage_key}.enc"
    if not target.exists():
        raise FileNotFoundError(f"Vault object '{storage_key}' not found.")
    return decrypt_bytes(target.read_bytes())


def delete_vault_object(user_id: str | int, storage_key: str) -> bool:
    """Delete encrypted vault object from disk."""
    base_dir = Path(get_settings().VAULT_STORAGE_DIR)
    target = base_dir / str(user_id) / f"{storage_key}.enc"
    if target.exists():
        target.unlink()
        return True
    return False
