"""RAG Assistant & Admin Management Routes (FR-AI-001/002, FR-DM-001/002, FR-AUTH-005)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.deps import require_admin
from backend.app.api.schemas import RagQueryRequest, RegulatoryValueUpdateRequest
from backend.app.db.models import AuditLog, RegulatoryValue, User
from backend.app.db.session import get_db
from backend.app.rag.schemas import RagQueryRequest as RagServiceRequest
from backend.app.rag.schemas import VALID_DOMAINS
from backend.app.rag.service import get_rag_service

router = APIRouter(tags=["RAG Assistant & Admin"])


@router.post("/rag/query")
def rag_query_endpoint(payload: RagQueryRequest) -> dict:
    """Execute citation-grounded RAG query with PII stripping and BR-001/003/014 enforcement."""
    if payload.domain_filter and payload.domain_filter not in VALID_DOMAINS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid domain_filter '{payload.domain_filter}'. Valid: {VALID_DOMAINS}.",
        )
    rag_res = get_rag_service().query(
        RagServiceRequest(
            query_text=payload.query_text,
            domain_filter=payload.domain_filter,
            top_k=payload.top_k,
        )
    )
    return rag_res.to_dict()


@router.get("/admin/regulatory-values")
def list_regulatory_values(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """List all versioned regulatory values (ADMIN only)."""
    rows = db.scalars(
        select(RegulatoryValue).order_by(RegulatoryValue.reg_key, RegulatoryValue.is_active.desc())
    ).all()
    return {
        "items": [
            {
                "reg_id": r.reg_id,
                "reg_key": r.reg_key,
                "label": r.label,
                "numeric_value": r.numeric_value,
                "currency": r.currency,
                "effective_from": r.effective_from,
                "effective_to": r.effective_to,
                "is_active": r.is_active,
                "source_url": r.source_url,
                "verification_status": r.verification_status,
            }
            for r in rows
        ]
    }


@router.put("/admin/regulatory-values")
def update_regulatory_value(
    payload: RegulatoryValueUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """Version a regulatory value, preserving historical records and writing AuditLog (BR-011)."""
    try:
        numeric_val = float(payload.value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="value must be numeric.") from exc

    active_rows = db.scalars(
        select(RegulatoryValue).where(
            RegulatoryValue.reg_key == payload.key,
            RegulatoryValue.is_active == True,
        )
    ).all()
    for old in active_rows:
        old.is_active = False
        old.effective_to = payload.effective_from

    new_reg = RegulatoryValue(
        reg_id=f"{payload.key}_{uuid.uuid4().hex[:8]}",
        reg_key=payload.key,
        label=payload.notes or payload.key,
        numeric_value=numeric_val,
        currency=payload.unit or "EUR",
        effective_from=payload.effective_from,
        effective_to=None,
        is_active=True,
        source_url=payload.source_url,
        verification_status=payload.verification_status,
    )
    db.add(new_reg)
    db.add(
        AuditLog(
            user_id=admin.user_id,
            action="UPDATE_REGULATORY_VALUE",
            target_entity="regulatory_values",
            target_id=new_reg.reg_id,
            details_json={
                "reg_key": payload.key,
                "numeric_value": numeric_val,
                "effective_from": payload.effective_from,
            },
        )
    )
    db.commit()
    return {
        "reg_id": new_reg.reg_id,
        "reg_key": new_reg.reg_key,
        "numeric_value": new_reg.numeric_value,
        "currency": new_reg.currency,
        "effective_from": new_reg.effective_from,
        "is_active": new_reg.is_active,
    }


@router.post("/admin/pipeline/run")
def run_pipeline_endpoint(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    """Record admin-triggered pipeline run in AuditLog (ADMIN only)."""
    audit = AuditLog(
        user_id=admin.user_id,
        action="TRIGGER_PIPELINE",
        target_entity="navigo_pipeline",
        target_id="manual_run",
        details_json={"triggered_at": datetime.now(timezone.utc).isoformat()},
    )
    db.add(audit)
    db.commit()
    return {
        "status": "accepted",
        "audit_id": audit.audit_id,
        "message": "Data pipeline run logged. Use navigo_pipeline.orchestrator for full crawl.",
    }
