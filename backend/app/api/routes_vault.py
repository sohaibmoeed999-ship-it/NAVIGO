"""Encrypted Student Document Vault Routes (FR-VLT-001, FR-VLT-002, BR-016)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.api.schemas import VaultStatusUpdateRequest
from backend.app.db.models import User, UserDocument
from backend.app.db.session import get_db
from backend.app.services.config import get_settings
from backend.app.services.vault import (
    ALLOWED_DOC_CATEGORIES,
    ALLOWED_READINESS_STATUSES,
    build_standardized_filename,
    compute_sha256,
    delete_vault_object,
    detect_mime_from_magic_bytes,
    read_encrypted_vault_object,
    save_encrypted_vault_object,
)

router = APIRouter(prefix="/vault", tags=["Student Document Vault"])


def _serialize_doc(doc: UserDocument) -> dict:
    return {
        "doc_id": doc.doc_id,
        "doc_category": doc.doc_category,
        "original_filename": doc.original_filename,
        "standardized_filename": doc.standardized_filename,
        "mime_type": doc.mime_type,
        "file_size_bytes": doc.file_size_bytes,
        "sha256_hash": doc.sha256_hash,
        "readiness_status": doc.readiness_status,
        "created_at": doc.created_at.isoformat(),
        "updated_at": doc.updated_at.isoformat(),
    }


@router.get("/documents")
def list_vault_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """List documents owned by the authenticated student."""
    docs = db.scalars(
        select(UserDocument)
        .where(UserDocument.user_id == current_user.user_id)
        .order_by(UserDocument.created_at.desc())
    ).all()
    return {"items": [_serialize_doc(d) for d in docs]}


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_vault_document(
    file: UploadFile = File(...),
    doc_category: str = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Validate, encrypt (AES-256-GCM), rename, and store a student document (<=10 MB)."""
    settings = get_settings()
    cat = doc_category.strip().upper()
    if cat not in ALLOWED_DOC_CATEGORIES:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid doc_category '{doc_category}'. Allowed: {sorted(ALLOWED_DOC_CATEGORIES)}.",
        )

    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=422, detail="Uploaded file is empty.")
    if len(raw_bytes) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=422,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    detected = detect_mime_from_magic_bytes(raw_bytes)
    if not detected:
        raise HTTPException(
            status_code=422,
            detail="Unsupported file format. Only valid PDF, PNG, or JPEG files are allowed.",
        )
    mime_type, ext = detected

    existing_count = (
        db.query(UserDocument)
        .filter(
            UserDocument.user_id == current_user.user_id,
            UserDocument.doc_category == cat,
        )
        .count()
    )
    std_name = build_standardized_filename(
        full_name=current_user.full_name or current_user.email,
        doc_category=cat,
        seq=existing_count + 1,
        ext=ext,
    )
    sha256_hex = compute_sha256(raw_bytes)
    storage_key = f"{uuid.uuid4()}"

    save_encrypted_vault_object(current_user.user_id, storage_key, raw_bytes)

    doc = UserDocument(
        user_id=current_user.user_id,
        doc_category=cat,
        original_filename=file.filename or std_name,
        standardized_filename=std_name,
        mime_type=mime_type,
        file_size_bytes=len(raw_bytes),
        sha256_hash=sha256_hex,
        s3_key=storage_key,
        readiness_status="UPLOADED",
    )
    db.add(doc)
    db.commit()
    return _serialize_doc(doc)


@router.get("/documents/{doc_id}/download")
def download_vault_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Decrypt and download a document owned by the authenticated student."""
    doc = db.get(UserDocument, doc_id)
    if not doc or doc.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Document not found.")

    try:
        plaintext = read_encrypted_vault_object(current_user.user_id, doc.s3_key)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Encrypted vault object missing.") from exc

    return Response(
        content=plaintext,
        media_type=doc.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{doc.standardized_filename}"'
        },
    )


@router.put("/documents/{doc_id}")
def update_vault_document_status(
    doc_id: str,
    payload: VaultStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Update document readiness status (FR-VLT-002)."""
    status_val = payload.status.strip().upper()
    if status_val not in ALLOWED_READINESS_STATUSES:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid readiness status. Allowed: {sorted(ALLOWED_READINESS_STATUSES)}.",
        )
    doc = db.get(UserDocument, doc_id)
    if not doc or doc.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Document not found.")

    doc.readiness_status = status_val
    db.commit()
    return _serialize_doc(doc)


@router.delete("/documents/{doc_id}")
def delete_vault_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Permanently delete both the encrypted vault object and DB metadata."""
    doc = db.get(UserDocument, doc_id)
    if not doc or doc.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Document not found.")

    delete_vault_object(current_user.user_id, doc.s3_key)
    db.delete(doc)
    db.commit()
    return {"message": "Document permanently deleted."}
