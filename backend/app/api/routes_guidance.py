"""German Missions, Visa Rules & Pakistani Authorities Routes (FR-VISA-001/002, FR-DOC-001)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.models import (
    DocProcedure,
    MissionPK,
    PKAuthority,
    RegulatoryValue,
    VisaRule,
)
from backend.app.db.session import get_db
from backend.app.services.jurisdiction import resolve_mission_jurisdiction

router = APIRouter(tags=["Missions, Visa Rules & Pakistani Authorities"])


@router.get("/missions")
def list_missions(
    province: str | None = Query(default=None),
    city: str | None = Query(default=None),
    mission_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict:
    """List German Missions in Pakistan with BR-002/003 jurisdiction & service boundaries."""
    stmt = select(MissionPK)
    if mission_id:
        stmt = stmt.where(MissionPK.mission_id == mission_id)
    rows = db.scalars(stmt).all()

    resolved = None
    if province:
        try:
            j = resolve_mission_jurisdiction(province=province, city=city)
            resolved = {
                "mission_id": j.mission_id,
                "mission_name": j.mission_name,
                "honorary_consul_id": j.honorary_consul_id,
                "advisory": j.advisory,
            }
        except ValueError:
            resolved = None

    items = []
    for m in rows:
        service_warning = None
        if m.mission_id == "DE-PAK-LAHORE-HC":
            service_warning = "No Visas / No Passports / No Marriage Docs / No German Translation Attestation. Lahore & Sargodha divisions only."
        elif m.mission_id == "DE-PAK-QUETTA-HC":
            service_warning = "Verification Required — Contact Consulate General Karachi for student visas and blocked-account matters."
        items.append(
            {
                "mission_id": m.mission_id,
                "office_name": m.office_name,
                "office_type": m.office_type,
                "head_of_mission": m.head_of_mission,
                "city": m.city,
                "province": m.province,
                "jurisdiction": m.jurisdiction,
                "supervising_mission": m.supervising_mission,
                "address": m.address,
                "email": m.email,
                "telephone": m.telephone,
                "emergency_phone": m.emergency_phone,
                "opening_hours": m.opening_hours,
                "student_visa_supported": m.student_visa_supported,
                "blocked_account_attestation": m.blocked_account_attestation,
                "certified_study_copies": m.certified_study_copies,
                "service_warning": service_warning,
                "official_url": m.official_url,
                "verification_status": m.verification_status,
                "last_verified_at": m.last_verified_at,
            }
        )

    return {"resolved_jurisdiction": resolved, "items": items}


@router.get("/visa-rules")
def list_visa_rules(
    jurisdiction: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict:
    """List student visa rules, portal workflow, and BR-001/008/009/010 notices."""
    stmt = select(VisaRule)
    if jurisdiction:
        stmt = stmt.where(VisaRule.jurisdiction.ilike(f"%{jurisdiction}%"))
    rows = db.scalars(stmt).all()

    return {
        "policy_highlights": {
            "aps_required": False,
            "aps_notice": "Pakistan has NO APS office; APS certification is never required (BR-001).",
            "remonstration_abolished_effective": "2025-07-01",
            "remonstration_notice": "Formal visa remonstration was abolished effective 1 July 2025 (BR-009).",
            "mandatory_portal_uploads": "Previous degree certificates and transcripts must be uploaded on digital.diplo.de/studium even if fields appear optional (BR-008).",
            "legalisation_status": "Diplomatic legalisation is suspended; Amtshilfe verification may be requested (BR-010).",
        },
        "items": [
            {
                "rule_id": r.rule_id,
                "mission_id": r.mission_id,
                "topic": r.topic,
                "jurisdiction": r.jurisdiction,
                "requirement_summary": r.requirement_summary,
                "required_documents": r.required_documents,
                "financial_threshold_eur": r.financial_threshold_eur,
                "processing_notes": r.processing_notes,
                "official_url": r.official_url,
                "source_url": r.source_url,
                "effective_from": r.effective_from,
                "verification_status": r.verification_status,
                "last_verified_at": r.last_verified_at,
            }
            for r in rows
        ],
    }


@router.get("/pakistan-authorities")
def list_pakistan_authorities(db: Session = Depends(get_db)) -> dict:
    """List Pakistani authorities (BISE, IBCC, HEC, MOFA, NADRA, Police) with versioned fees (BR-011)."""
    authorities = db.scalars(select(PKAuthority)).all()
    procedures = db.scalars(select(DocProcedure)).all()
    active_regs = {
        r.reg_id: {
            "reg_key": r.reg_key,
            "label": r.label,
            "numeric_value": r.numeric_value,
            "currency": r.currency,
            "effective_from": r.effective_from,
            "source_url": r.source_url,
            "verification_status": r.verification_status,
        }
        for r in db.scalars(select(RegulatoryValue).where(RegulatoryValue.is_active == True)).all()
    }

    procs_by_auth: dict[str, list[dict]] = {}
    for p in procedures:
        if p.authority_id:
            procs_by_auth.setdefault(p.authority_id, []).append(
                {
                    "proc_id": p.proc_id,
                    "title": p.title,
                    "category": p.category,
                    "qualification_scope": p.qualification_scope,
                    "milestone_no": p.milestone_no,
                    "process_steps": p.process_steps,
                    "is_conditional": p.is_conditional,
                    "condition_note": p.condition_note,
                    "estimated_timeline": p.estimated_timeline,
                    "validity_notes": p.validity_notes,
                    "online_portal_url": p.online_portal_url,
                    "source_url": p.source_url,
                    "last_verified_at": p.last_verified_at,
                    "regulatory_fee": active_regs.get(p.reg_id) if p.reg_id else None,
                }
            )

    return {
        "aps_required": False,
        "items": [
            {
                "authority_id": a.authority_id,
                "name": a.name,
                "category": a.category,
                "province_scope": a.province_scope,
                "online_portal_url": a.online_portal_url,
                "source_url": a.source_url,
                "verification_status": a.verification_status,
                "procedures": procs_by_auth.get(a.authority_id, []),
            }
            for a in authorities
        ],
    }
