"""Financial Calculators & Conditional Document DAG Routes (FR-FIN-001, FR-FIN-002, FR-DOC-002)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.schemas import BavarianGradeRequest, SperrkontoRequest
from backend.app.db.models import RegulatoryValue
from backend.app.db.session import get_db
from backend.app.services.calculators import calculate_bavarian_grade, calculate_sperrkonto
from backend.app.services.document_dag import build_conditional_document_dag

router = APIRouter(prefix="/tools", tags=["Tools & Calculators"])


@router.post("/bavarian-grade")
def bavarian_grade_endpoint(payload: BavarianGradeRequest) -> dict:
    """Convert Pakistani percentage/CGPA to German 1.0-4.0 scale (BR-013)."""
    try:
        res = calculate_bavarian_grade(
            obtained_grade=payload.obtained_grade,
            max_grade=payload.max_grade,
            min_passing_grade=payload.min_passing_grade,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "exact_grade": res.exact_grade,
        "rounded_grade": res.rounded_grade,
        "classification": res.classification,
        "formula_used": res.formula_used,
        "scale_bounds": {"min": 1.0, "max": 4.0},
    }


@router.post("/sperrkonto")
def sperrkonto_endpoint(payload: SperrkontoRequest, db: Session = Depends(get_db)) -> dict:
    """Compute required Sperrkonto deposit using active RegulatoryValue (BR-007, BR-011, BR-012)."""
    monthly_reg = db.scalar(
        select(RegulatoryValue).where(
            RegulatoryValue.reg_key == "sperrkonto_monthly_eur",
            RegulatoryValue.is_active == True,
        )
    )
    att_reg = db.scalar(
        select(RegulatoryValue).where(
            RegulatoryValue.reg_key == "blocked_account_attestation_fee_eur",
            RegulatoryValue.is_active == True,
        )
    )
    try:
        res = calculate_sperrkonto(
            duration_months=payload.duration_months,
            monthly_scholarship_eur=payload.monthly_scholarship_eur,
            scholarship_qualifies_for_visa=payload.scholarship_qualifies_for_visa,
            monthly_rate_eur=monthly_reg.numeric_value if monthly_reg else 992.0,
            effective_from=monthly_reg.effective_from if monthly_reg else "2025-01-01",
            source_url=monthly_reg.source_url
            if monthly_reg
            else "https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104",
            attestation_fee_eur=att_reg.numeric_value if att_reg else 25.0,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "duration_months": res.duration_months,
        "monthly_rate_eur": res.monthly_rate_eur,
        "annual_rate_eur": res.annual_rate_eur,
        "gross_required_eur": res.gross_required_eur,
        "qualifying_scholarship_deduction_eur": res.qualifying_scholarship_deduction_eur,
        "net_required_eur": res.net_required_eur,
        "effective_from": res.effective_from,
        "source_url": res.source_url,
        "attestation_fee_note": res.attestation_fee_note,
        "neutrality_disclaimer": res.neutrality_disclaimer,
        "providers": res.providers,
        "scholarship_warning": res.scholarship_warning,
    }


@router.get("/document-dag")
def document_dag_endpoint(
    qualification: str = Query(..., description="HSSC, A-Levels, BS 4-Year, or Master"),
    target_degree: str = Query(default="Master"),
    pcc_requested: bool = Query(default=False),
    non_english_german_doc: bool = Query(default=False),
) -> dict:
    """Compute conditional Pakistani document attestation DAG (BR-001, BR-004, BR-005, BR-006)."""
    try:
        return build_conditional_document_dag(
            qualification=qualification,
            target_degree=target_degree,
            pcc_requested=pcc_requested,
            non_english_german_doc=non_english_german_doc,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
