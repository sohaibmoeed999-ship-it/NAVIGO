"""Idempotent database seed loader for NAVIGO.

Loads curated YAML baselines (`config/top_50_universities.yaml`,
`config/curated_pakistan_missions_and_docs.yaml`), master Excel datasets
(`data/excel/navigo_master_data.xlsx`), versioned regulatory values (BR-011),
Pakistani authorities, and the conditional document procedure DAG (BR-004..006).

Usage:
    python -m backend.app.db.seed
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import openpyxl
import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.models import (
    AdmissionReq,
    AuditLog,
    Course,
    DocProcedure,
    MissionPK,
    PKAuthority,
    ProcedureDep,
    RegulatoryValue,
    Scholarship,
    University,
    VisaRule,
)
from backend.app.db.session import REPO_ROOT, SessionLocal, init_db

logger = logging.getLogger(__name__)

EXCEL_PATH = REPO_ROOT / "data" / "excel" / "navigo_master_data.xlsx"
TOP_50_YAML = REPO_ROOT / "config" / "top_50_universities.yaml"
CURATED_PK_YAML = REPO_ROOT / "config" / "curated_pakistan_missions_and_docs.yaml"


def _as_bool(val: Any, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return default
    return str(val).strip().lower() in {"true", "1", "yes", "y"}


def _as_int(val: Any, default: int = 0) -> int:
    if val is None or val == "":
        return default
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return default


def _as_str(val: Any, default: str = "") -> str:
    if val is None:
        return default
    return str(val).strip()


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _read_excel_sheet(wb: openpyxl.Workbook, sheet_name: str) -> list[dict[str, Any]]:
    if sheet_name not in wb.sheetnames:
        return []
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(rows[0])]
    records: list[dict[str, Any]] = []
    for row in rows[1:]:
        if all(cell is None or str(cell).strip() == "" for cell in row):
            continue
        records.append({headers[i]: row[i] if i < len(row) else None for i in range(len(headers))})
    return records


def _seed_regulatory_values(db: Session) -> dict[str, str]:
    """Seed versioned statutory fees & financial thresholds (BR-011)."""
    reg_entries = [
        {
            "reg_id": "sperrkonto_monthly_eur_2025",
            "reg_key": "sperrkonto_monthly_eur",
            "label": "Blocked Account (Sperrkonto) Monthly Requirement",
            "numeric_value": 992.0,
            "currency": "EUR",
            "effective_from": "2025-01-01",
            "effective_to": None,
            "is_active": True,
            "source_url": "https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104",
            "verification_status": "Verified",
        },
        {
            "reg_id": "sperrkonto_annual_eur_2025",
            "reg_key": "sperrkonto_annual_eur",
            "label": "Blocked Account (Sperrkonto) Annual Requirement (12 months)",
            "numeric_value": 11904.0,
            "currency": "EUR",
            "effective_from": "2025-01-01",
            "effective_to": None,
            "is_active": True,
            "source_url": "https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104",
            "verification_status": "Verified",
        },
        {
            "reg_id": "visa_fee_eur_2025",
            "reg_key": "visa_fee_eur",
            "label": "German National Student Visa (Category D) Fee",
            "numeric_value": 75.0,
            "currency": "EUR",
            "effective_from": "2025-01-01",
            "effective_to": None,
            "is_active": True,
            "source_url": "https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104",
            "verification_status": "Verified",
        },
        {
            "reg_id": "sperrkonto_attestation_fee_eur_2025",
            "reg_key": "sperrkonto_attestation_fee_eur",
            "label": "Blocked Account Signature Attestation Fee",
            "numeric_value": 25.0,
            "currency": "EUR",
            "effective_from": "2025-01-01",
            "effective_to": None,
            "is_active": True,
            "source_url": "https://pakistan.diplo.de/pk-en/service/1995528-1995528",
            "verification_status": "Verified",
        },
        {
            "reg_id": "hec_attestation_fee_pkr_2025",
            "reg_key": "hec_attestation_fee_pkr",
            "label": "HEC e-Attestation Fee per Document",
            "numeric_value": 3000.0,
            "currency": "PKR",
            "effective_from": "2025-01-01",
            "effective_to": None,
            "is_active": True,
            "source_url": "https://www.hec.gov.pk/english/services/students/das/Pages/Degree-Attestation.aspx",
            "verification_status": "Verified",
        },
        {
            "reg_id": "ibcc_attestation_fee_pkr_2025",
            "reg_key": "ibcc_attestation_fee_pkr",
            "label": "IBCC Attestation Fee per Original Certificate/DMC",
            "numeric_value": 1200.0,
            "currency": "PKR",
            "effective_from": "2025-01-01",
            "effective_to": None,
            "is_active": True,
            "source_url": "https://ibcc.edu.pk/attestation-application-process/",
            "verification_status": "Verified",
        },
        {
            "reg_id": "amtshilfe_verification_fee_pkr_2025",
            "reg_key": "amtshilfe_verification_fee_pkr",
            "label": "German Mission Amtshilfe Lawyer Verification Fee",
            "numeric_value": 75000.0,
            "currency": "PKR",
            "effective_from": "2025-01-01",
            "effective_to": "2026-08-31",
            "is_active": True,
            "source_url": "https://pakistan.diplo.de/pk-en/service/legal-uess-1680522",
            "verification_status": "Verified",
        },
    ]
    key_to_id: dict[str, str] = {}
    for entry in reg_entries:
        db.merge(RegulatoryValue(**entry))
        key_to_id[entry["reg_key"]] = entry["reg_id"]
    return key_to_id


def _seed_universities(db: Session, excel_rows: list[dict[str, Any]], yaml_data: dict[str, Any]) -> dict[str, str]:
    """Seed universities from Excel + Top 50 YAML metadata. Returns lowercase name -> university_id."""
    yaml_by_id = {u["university_id"]: u for u in yaml_data.get("universities", []) if "university_id" in u}
    seen_ids: set[str] = set()
    name_to_id: dict[str, str] = {}

    for row in excel_rows:
        uid = _as_str(row.get("university_id"))
        if not uid or uid in seen_ids:
            continue
        seen_ids.add(uid)
        y = yaml_by_id.get(uid, {})
        name = _as_str(row.get("name")) or _as_str(y.get("name"))
        uni = University(
            university_id=uid,
            name=name,
            city=_as_str(row.get("city")) or _as_str(y.get("city")),
            federal_state=_as_str(row.get("federal_state")) or _as_str(y.get("federal_state")),
            institution_type=_as_str(row.get("institution_type")) or _as_str(y.get("institution_type"), "University"),
            ownership=_as_str(row.get("ownership")) or _as_str(y.get("ownership"), "Public"),
            tuition_free_eu=_as_bool(row.get("tuition_free_eu"), True),
            non_eu_tuition_eur=_as_str(row.get("non_eu_tuition_eur")) or _as_str(y.get("non_eu_tuition_eur"), "0"),
            semester_fee_eur=_as_str(row.get("semester_fee_eur")) or None,
            english_program_count=_as_int(row.get("english_program_count"), 0),
            german_program_count=_as_int(row.get("german_program_count"), 0),
            supports_bachelor=_as_bool(row.get("supports_bachelor"), True),
            supports_master=_as_bool(row.get("supports_master"), True),
            deutschlandstipendium_available=_as_bool(row.get("deutschlandstipendium_available"), False),
            application_route=_as_str(row.get("application_route")) or _as_str(y.get("application_route"), "uni-assist"),
            ranking_basis=_as_str(y.get("ranking_basis")) or None,
            official_url=_as_str(row.get("official_url")) or _as_str(y.get("official_url")),
            source_url=_as_str(row.get("source_url")) or _as_str(y.get("official_url")),
            verification_status="Verified",
            last_verified_at=_as_str(row.get("last_verified_at")) or None,
        )
        db.merge(uni)
        name_to_id[name.lower()] = uid

    # Add any YAML universities missing from Excel
    for uid, y in yaml_by_id.items():
        if uid in seen_ids:
            continue
        name = _as_str(y.get("name"))
        uni = University(
            university_id=uid,
            name=name,
            city=_as_str(y.get("city")),
            federal_state=_as_str(y.get("federal_state")),
            institution_type=_as_str(y.get("institution_type"), "University"),
            ownership=_as_str(y.get("ownership"), "Public"),
            tuition_free_eu=_as_bool(y.get("tuition_free_eu"), True),
            non_eu_tuition_eur=_as_str(y.get("non_eu_tuition_eur"), "0"),
            application_route=_as_str(y.get("application_route"), "uni-assist"),
            ranking_basis=_as_str(y.get("ranking_basis")) or None,
            official_url=_as_str(y.get("official_url")),
            source_url=_as_str(y.get("official_url")),
            verification_status="Verified",
        )
        db.merge(uni)
        name_to_id[name.lower()] = uid

    return name_to_id


def _match_university_id(uni_name: str, name_to_id: dict[str, str]) -> str | None:
    lower = uni_name.lower().strip()
    if lower in name_to_id:
        return name_to_id[lower]
    for known_name, uid in name_to_id.items():
        if lower in known_name or known_name in lower:
            return uid
    return None


def _seed_courses(db: Session, excel_rows: list[dict[str, Any]], name_to_id: dict[str, str]) -> int:
    """Seed courses and baseline admission_reqs."""
    existing_ids = set(db.scalars(select(Course.course_id)).all())
    existing_req_course_ids = set(db.scalars(select(AdmissionReq.course_id)).all())
    count = 0

    for row in excel_rows:
        cid = _as_str(row.get("course_id"))
        if not cid or cid in existing_ids:
            continue
        existing_ids.add(cid)
        uni_name = _as_str(row.get("university_name"))
        elig = _as_str(row.get("eligibility_summary")) or None
        course = Course(
            course_id=cid,
            university_id=_match_university_id(uni_name, name_to_id),
            university_name=uni_name,
            program_title=_as_str(row.get("program_title")),
            degree_level=_as_str(row.get("degree_level"), "Master"),
            teaching_language=_as_str(row.get("teaching_language"), "English"),
            field_of_study=_as_str(row.get("field_of_study"), "General"),
            tuition_note=_as_str(row.get("tuition_note")) or None,
            intake_semesters=_as_str(row.get("intake_semesters")) or None,
            deadline_summary=_as_str(row.get("deadline_summary")) or None,
            eligibility_summary=elig,
            official_url=_as_str(row.get("official_url")),
            source_url=_as_str(row.get("source_url")),
            last_verified_at=_as_str(row.get("last_verified_at")) or None,
        )
        db.add(course)
        if cid not in existing_req_course_ids:
            lang = course.teaching_language.lower()
            cefr = "B2/C1 English (IELTS/TOEFL)" if "english" in lang else "C1 German (TestDaF/DSH)"
            db.add(
                AdmissionReq(
                    course_id=cid,
                    min_grade_german=2.5 if course.degree_level == "Master" else None,
                    language_cefr=cefr,
                    uni_assist_required="uni-assist" in (elig or "").lower(),
                    notes=elig,
                )
            )
            existing_req_course_ids.add(cid)
        count += 1
    return count


def _seed_scholarships(db: Session, excel_rows: list[dict[str, Any]]) -> int:
    seen: set[str] = set()
    count = 0
    for row in excel_rows:
        sid = _as_str(row.get("scholarship_id"))
        if not sid or sid in seen:
            continue
        seen.add(sid)
        provider = _as_str(row.get("provider"))
        country = _as_str(row.get("country_source"), "Germany")
        reduces = _as_bool(row.get("reduces_blocked_account"), False)
        # BR-007: Only HEC Pakistan or German public/DAAD bodies qualify as official visa financial proof
        qualifies = (
            reduces
            or "daad" in provider.lower()
            or "hec" in provider.lower()
            or "deutschlandstipendium" in _as_str(row.get("title")).lower()
            or country in {"Germany", "Joint_Germany_Pakistan"}
        )
        db.merge(
            Scholarship(
                scholarship_id=sid,
                title=_as_str(row.get("title")),
                provider=provider,
                country_source=country,
                eligible_degrees=_as_str(row.get("eligible_degrees"), "Master"),
                monthly_stipend_eur=_as_str(row.get("monthly_stipend_eur"), "See official call"),
                covers_health_insurance=_as_bool(row.get("covers_health_insurance"), False),
                reduces_blocked_account=reduces,
                qualifies_for_visa_proof=qualifies,
                application_window=_as_str(row.get("application_window")) or None,
                eligibility_summary=_as_str(row.get("eligibility_summary")) or None,
                status=_as_str(row.get("status"), "Check_Portal"),
                official_url=_as_str(row.get("official_url")),
                source_url=_as_str(row.get("source_url")),
                last_verified_at=_as_str(row.get("last_verified_at")) or None,
            )
        )
        count += 1
    return count


def _seed_missions_and_visa_rules(
    db: Session,
    missions_rows: list[dict[str, Any]],
    visa_rows: list[dict[str, Any]],
    curated_yaml: dict[str, Any],
    reg_map: dict[str, str],
) -> None:
    # Missions: prefer Excel + fallback/enrich from curated YAML
    yaml_missions = {m["office_id"]: m for m in curated_yaml.get("missions_pakistan", []) if "office_id" in m}
    seen_missions: set[str] = set()

    for row in missions_rows:
        oid = _as_str(row.get("office_id"))
        if not oid:
            continue
        seen_missions.add(oid)
        ym = yaml_missions.get(oid, {})
        db.merge(
            MissionPK(
                mission_id=oid,
                office_name=_as_str(row.get("office_name")) or _as_str(ym.get("office_name")),
                office_type=_as_str(row.get("office_type")) or _as_str(ym.get("office_type")),
                head_of_mission=_as_str(row.get("head_of_mission")) or _as_str(ym.get("head_of_mission")) or None,
                city=_as_str(row.get("city")) or _as_str(ym.get("city")),
                province=_as_str(row.get("province")) or _as_str(ym.get("province")),
                jurisdiction=_as_str(row.get("jurisdiction")) or _as_str(ym.get("jurisdiction")),
                supervising_mission=_as_str(row.get("supervising_mission")) or _as_str(ym.get("supervising_mission")) or None,
                address=_as_str(row.get("address")) or _as_str(ym.get("address")) or None,
                email=_as_str(row.get("email")) or _as_str(ym.get("email")) or None,
                telephone=_as_str(row.get("telephone")) or _as_str(ym.get("telephone")) or None,
                emergency_phone=_as_str(row.get("emergency_phone")) or _as_str(ym.get("emergency_phone")) or None,
                opening_hours=_as_str(row.get("opening_hours")) or _as_str(ym.get("opening_hours")) or None,
                student_visa_supported=_as_bool(row.get("student_visa_supported"), bool(ym.get("student_visa_supported", False))),
                blocked_account_attestation=_as_bool(row.get("blocked_account_attestation"), bool(ym.get("blocked_account_attestation", False))),
                certified_study_copies=_as_bool(row.get("certified_study_copies"), bool(ym.get("certified_study_copies", False))),
                official_url=_as_str(row.get("official_url")) or _as_str(ym.get("official_url")),
                verification_status=_as_str(row.get("verification_status")) or _as_str(ym.get("verification_status"), "Officially listed"),
                last_verified_at=_as_str(row.get("last_verified_at")) or None,
            )
        )

    for oid, ym in yaml_missions.items():
        if oid in seen_missions:
            continue
        db.merge(
            MissionPK(
                mission_id=oid,
                office_name=_as_str(ym.get("office_name")),
                office_type=_as_str(ym.get("office_type")),
                head_of_mission=_as_str(ym.get("head_of_mission")) or None,
                city=_as_str(ym.get("city")),
                province=_as_str(ym.get("province")),
                jurisdiction=_as_str(ym.get("jurisdiction")),
                supervising_mission=_as_str(ym.get("supervising_mission")) or None,
                address=_as_str(ym.get("address")) or None,
                email=_as_str(ym.get("email")) or None,
                telephone=_as_str(ym.get("telephone")) or None,
                emergency_phone=_as_str(ym.get("emergency_phone")) or None,
                opening_hours=_as_str(ym.get("opening_hours")) or None,
                student_visa_supported=bool(ym.get("student_visa_supported", False)),
                blocked_account_attestation=bool(ym.get("blocked_account_attestation", False)),
                certified_study_copies=bool(ym.get("certified_study_copies", False)),
                official_url=_as_str(ym.get("official_url")),
                verification_status=_as_str(ym.get("verification_status"), "Officially listed"),
            )
        )

    # Visa rules
    seen_rules: set[str] = set()
    for row in visa_rows:
        rid = _as_str(row.get("rule_id"))
        if not rid or rid in seen_rules:
            continue
        seen_rules.add(rid)
        reg_id = reg_map.get("sperrkonto_monthly_eur") if "992" in _as_str(row.get("financial_threshold_eur")) else None
        db.merge(
            VisaRule(
                rule_id=rid,
                mission_id=None,
                reg_id=reg_id,
                topic=_as_str(row.get("topic")),
                jurisdiction=_as_str(row.get("jurisdiction"), "All Pakistan"),
                requirement_summary=_as_str(row.get("requirement_summary")),
                required_documents=_as_str(row.get("required_documents")) or None,
                financial_threshold_eur=_as_str(row.get("financial_threshold_eur")) or None,
                processing_notes=_as_str(row.get("processing_notes")) or None,
                official_url=_as_str(row.get("official_url")),
                source_url=_as_str(row.get("source_url")),
                effective_from="2025-01-01",
                verification_status="Verified",
                last_verified_at=_as_str(row.get("last_verified_at")) or None,
            )
        )


def _seed_pk_authorities_and_procedures(
    db: Session,
    pk_doc_rows: list[dict[str, Any]],
    reg_map: dict[str, str],
) -> None:
    """Seed Pakistani authorities, conditional document procedures, and DAG edges (BR-004..006)."""
    authorities = [
        {
            "authority_id": "BISE",
            "name": "Board of Intermediate & Secondary Education (BISE)",
            "category": "School / Board Certificate Verification",
            "province_scope": "Provincial (Punjab / Sindh / KP / Balochistan / FBISE)",
            "online_portal_url": "https://www.fbise.edu.pk/",
            "source_url": "https://ibcc.edu.pk/attestation-application-process/",
            "verification_status": "Verified",
        },
        {
            "authority_id": "IBCC",
            "name": "Inter Boards Coordination Commission (IBCC)",
            "category": "School / Board Certificate Attestation & Equivalence",
            "province_scope": "Federal (Islamabad & Regional Offices)",
            "online_portal_url": "https://attest.ibcc.edu.pk/",
            "source_url": "https://ibcc.edu.pk/attestation-application-process/",
            "verification_status": "Verified",
        },
        {
            "authority_id": "HEC",
            "name": "Higher Education Commission (HEC) Pakistan",
            "category": "Degree Attestation",
            "province_scope": "Federal (Online 24/7)",
            "online_portal_url": "https://eservices.hec.gov.pk/",
            "source_url": "https://www.hec.gov.pk/english/services/students/das/Pages/Degree-Attestation.aspx",
            "verification_status": "Verified",
        },
        {
            "authority_id": "MOFA",
            "name": "Ministry of Foreign Affairs (MOFA) Pakistan",
            "category": "Apostille & Legalization",
            "province_scope": "Federal (Islamabad & FALO Offices)",
            "online_portal_url": "https://attestation.mofa.gov.pk/apostille-checklist",
            "source_url": "https://attestation.mofa.gov.pk/how-it-works",
            "verification_status": "Verified",
        },
        {
            "authority_id": "NADRA",
            "name": "NADRA Pakistan",
            "category": "Identity & Family Records",
            "province_scope": "Federal (Online Pak-ID & NADRA Centers)",
            "online_portal_url": "https://www.nadra.gov.pk/identityDocument/certificates/frc",
            "source_url": "https://www.nadra.gov.pk/identityDocument",
            "verification_status": "Verified",
        },
        {
            "authority_id": "POLICE_PKM",
            "name": "Provincial Police / ICT Police / PKM",
            "category": "Police Clearance",
            "province_scope": "Provincial (Punjab PKM / ICT / Sindh / KP / Balochistan)",
            "online_portal_url": "https://pkm.punjab.gov.pk/",
            "source_url": "https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104",
            "verification_status": "Verified",
        },
    ]
    for auth in authorities:
        db.merge(PKAuthority(**auth))
    db.flush()

    # Index Excel Pakistan_Documents by doc_id for enrichment
    excel_docs = {_as_str(r.get("doc_id")): r for r in pk_doc_rows if _as_str(r.get("doc_id"))}
    hec_row = excel_docs.get("hec_online_das_verified", {})
    ibcc_row = excel_docs.get("ibcc_matric_inter_verified", {})
    mofa_row = excel_docs.get("mofa_apostille_verified", {})
    nadra_row = excel_docs.get("nadra_identity_frc_verified", {})
    pcc_row = excel_docs.get("pcc_conditional_guidance", {})

    procedures = [
        {
            "proc_id": "bise_verification",
            "authority_id": "BISE",
            "reg_id": None,
            "title": "BISE Online Board Verification (SSC / HSSC)",
            "category": "School_Attestation",
            "qualification_scope": "HSSC",
            "milestone_no": 1,
            "steps_json": [
                "Apply for online board verification from your respective BISE/FBISE portal.",
                "Obtain sealed envelope / digital verification reference before booking IBCC.",
            ],
            "process_steps": "Obtain online board verification from your respective BISE/BTE before IBCC attestation.",
            "is_conditional": False,
            "condition_note": "Required for Matric (SSC) and Intermediate (HSSC) path only (not O/A-Levels).",
            "estimated_timeline": "2-5 working days",
            "validity_notes": "Prerequisite for IBCC attestation of HSSC/SSC certificates.",
            "online_portal_url": "https://www.fbise.edu.pk/",
            "source_url": "https://ibcc.edu.pk/attestation-application-process/",
        },
        {
            "proc_id": "ibcc_hssc_attestation",
            "authority_id": "IBCC",
            "reg_id": reg_map.get("ibcc_attestation_fee_pkr"),
            "title": "IBCC Matric (SSC) & Intermediate (HSSC) Attestation",
            "category": "School_Attestation",
            "qualification_scope": "HSSC",
            "milestone_no": 1,
            "steps_json": [
                "Complete BISE online board verification first.",
                "Register at attest.ibcc.edu.pk and select Appointment, Courier, or Express.",
                "Pay PKR 1,200 per original certificate/DMC via 1Bill/UBL challan.",
                "Submit unlaminated originals, copy, CNIC copies, and board verification.",
            ],
            "process_steps": _as_str(ibcc_row.get("process_steps")) or "BISE -> IBCC portal -> Pay PKR 1,200/doc -> Submit originals.",
            "is_conditional": False,
            "condition_note": "Mandatory before MOFA Apostille for SSC/HSSC holders (BR-004, BR-005).",
            "estimated_timeline": _as_str(ibcc_row.get("estimated_timeline"), "Same day (Appointment), 1 hour (Express), 10 working days (Courier)"),
            "validity_notes": _as_str(ibcc_row.get("validity_notes"), "Fee: PKR 1,200/doc. Lifetime QR validity."),
            "online_portal_url": "https://attest.ibcc.edu.pk/",
            "source_url": "https://ibcc.edu.pk/attestation-application-process/",
        },
        {
            "proc_id": "ibcc_alevel_equivalence",
            "authority_id": "IBCC",
            "reg_id": reg_map.get("ibcc_attestation_fee_pkr"),
            "title": "IBCC O-Levels / A-Levels Equivalence Certificate",
            "category": "School_Attestation",
            "qualification_scope": "A_LEVELS",
            "milestone_no": 1,
            "steps_json": [
                "Gather Cambridge/Edexcel Statement of Results & Certificates (no BISE needed).",
                "Apply for IBCC Equivalence Certificate at attest.ibcc.edu.pk.",
                "Pay IBCC equivalence fee and collect attested equivalence certificate.",
            ],
            "process_steps": "Apply directly to IBCC for O/A-Level Equivalence Certificate (no BISE step required).",
            "is_conditional": False,
            "condition_note": "Mandatory for O/A-Levels path before MOFA Apostille (BR-004, BR-005).",
            "estimated_timeline": "5-10 working days",
            "validity_notes": "Required before MOFA Apostille for British-system O/A-Levels.",
            "online_portal_url": "https://attest.ibcc.edu.pk/",
            "source_url": "https://ibcc.edu.pk/attestation-application-process/",
        },
        {
            "proc_id": "hec_degree_attestation",
            "authority_id": "HEC",
            "reg_id": reg_map.get("hec_attestation_fee_pkr"),
            "title": "HEC University Degree & Transcript e-Attestation",
            "category": "Degree_Attestation",
            "qualification_scope": "BACHELOR,MASTER",
            "milestone_no": 1,
            "steps_json": [
                "Sign-up/login at eservices.hec.gov.pk and verify CNIC/degree spelling consistency.",
                "Enter degree/transcript details & upload clear PDF scans + CNIC (front/back).",
                "Pay Rs. 3,000/document via 1-Link/1-Bill & click Verify Payment.",
                "Wait for university/HEI online verification and download e-Attestation Certificate.",
            ],
            "process_steps": _as_str(hec_row.get("process_steps")) or "HEC e-Services -> Pay Rs. 3,000/doc -> HEI verification -> Download e-Attestation.",
            "is_conditional": False,
            "condition_note": "Mandatory for Bachelor's/Master's holders before MOFA Apostille (BR-004, BR-005).",
            "estimated_timeline": _as_str(hec_row.get("estimated_timeline"), "Depends on university/HEI verification turnaround"),
            "validity_notes": _as_str(hec_row.get("validity_notes"), "Fee: Rs. 3,000 per document (non-refundable)."),
            "online_portal_url": "https://eservices.hec.gov.pk/",
            "source_url": "https://www.hec.gov.pk/english/services/students/das/Pages/Degree-Attestation.aspx",
        },
        {
            "proc_id": "mofa_apostille",
            "authority_id": "MOFA",
            "reg_id": None,
            "title": "MOFA Apostille & Document Attestation",
            "category": "Apostille",
            "qualification_scope": "ALL",
            "milestone_no": 1,
            "steps_json": [
                "Ensure prior IBCC (SSC/HSSC/O-A Levels) or HEC (Degrees) attestation is completed.",
                "Register at attestation.mofa.gov.pk, complete profile, upload clear scans & submit.",
                "Wait for FALO officer review/approval, book appointment & pay challan online.",
                "Submit originals at FALO office (collection 1-3 hours).",
            ],
            "process_steps": _as_str(mofa_row.get("process_steps")) or "Complete IBCC/HEC first -> MOFA portal -> FALO appointment.",
            "is_conditional": False,
            "condition_note": "HARD_BLOCKING prerequisite: IBCC or HEC attestation must be completed first (BR-005).",
            "estimated_timeline": _as_str(mofa_row.get("estimated_timeline"), "1-3 hours collection after approved FALO appointment"),
            "validity_notes": _as_str(mofa_row.get("validity_notes")),
            "online_portal_url": "https://attestation.mofa.gov.pk/apostille-checklist",
            "source_url": "https://attestation.mofa.gov.pk/how-it-works",
        },
        {
            "proc_id": "nadra_frc",
            "authority_id": "NADRA",
            "reg_id": None,
            "title": "CNIC, Passport & NADRA Family Registration Certificate (FRC)",
            "category": "Identity",
            "qualification_scope": "ALL",
            "milestone_no": 1,
            "steps_json": [
                "Ensure exact spelling consistency across CNIC, Passport, and all educational certificates.",
                "Apply for FRC online via Pak-ID or at a NADRA Registration Center if needed.",
            ],
            "process_steps": _as_str(nadra_row.get("process_steps")) or "Apply via Pak-ID or NADRA Center.",
            "is_conditional": False,
            "condition_note": "Foundational identity consistency check.",
            "estimated_timeline": "Check Pak-ID portal (Normal / Executive)",
            "validity_notes": _as_str(nadra_row.get("validity_notes")),
            "online_portal_url": "https://www.nadra.gov.pk/identityDocument/certificates/frc",
            "source_url": "https://www.nadra.gov.pk/identityDocument",
        },
        {
            "proc_id": "uni_application_submit",
            "authority_id": None,
            "reg_id": None,
            "title": "University & uni-assist Application Submission",
            "category": "Admission",
            "qualification_scope": "ALL",
            "milestone_no": 2,
            "steps_json": [
                "Shortlist up to 4 target German universities/programmes.",
                "Check whether application goes via uni-assist (VPD) or direct university portal.",
                "Submit certified copies / digital uploads before intake deadline.",
            ],
            "process_steps": "Submit university applications via uni-assist or direct portal.",
            "is_conditional": False,
            "condition_note": "Milestone 2: University Admission.",
            "estimated_timeline": "Winter intake: Jan-Jul | Summer intake: Jul-Jan",
            "validity_notes": "No APS Pakistan certificate required (BR-001).",
            "online_portal_url": "https://www.uni-assist.de/en/",
            "source_url": "https://www.daad.de/en/",
        },
        {
            "proc_id": "police_character_cert",
            "authority_id": "POLICE_PKM",
            "reg_id": None,
            "title": "Police Character Certificate (Conditional — Only If Requested)",
            "category": "Police_Clearance",
            "qualification_scope": "ALL",
            "milestone_no": 2,
            "steps_json": [
                "Do NOT treat as a universal default requirement unless requested by the Consular Services Portal or mission.",
                "If requested, apply via provincial police portal (e.g., PKM Punjab) or district police office.",
            ],
            "process_steps": _as_str(pcc_row.get("process_steps")) or "Conditional only if requested by portal/mission (BR-006).",
            "is_conditional": True,
            "condition_note": "Conditional: only required if explicitly requested by Consular Services Portal, mission, or university (BR-006).",
            "estimated_timeline": _as_str(pcc_row.get("estimated_timeline"), "3-10 working days"),
            "validity_notes": _as_str(pcc_row.get("validity_notes")),
            "online_portal_url": "https://pkm.punjab.gov.pk/",
            "source_url": "https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104",
        },
        {
            "proc_id": "sperrkonto_setup",
            "authority_id": None,
            "reg_id": reg_map.get("sperrkonto_monthly_eur"),
            "title": "Financial Proof: Blocked Account (Sperrkonto) / Scholarship",
            "category": "Financial_Proof",
            "qualification_scope": "ALL",
            "milestone_no": 3,
            "steps_json": [
                "Open a Blocked Account (992 EUR/month; 11,904 EUR/year) OR secure an official German/HEC scholarship (BR-007).",
                "If signature attestation is required (e.g. Deutsche Bank), book attestation at Islamabad, Karachi, or Lahore HC (25 EUR).",
            ],
            "process_steps": "Fund Sperrkonto (11,904 EUR/year) or attach official DAAD/HEC scholarship award.",
            "is_conditional": False,
            "condition_note": "Milestone 3: Visa & Financial Proof.",
            "estimated_timeline": "1-2 weeks",
            "validity_notes": "Provider-neutral guidance (BR-012).",
            "online_portal_url": "https://pakistan.diplo.de/pk-en/service/1995528-1995528",
            "source_url": "https://pakistan.diplo.de/pk-en/service/1995528-1995528",
        },
        {
            "proc_id": "visa_portal_submission",
            "authority_id": None,
            "reg_id": reg_map.get("visa_fee_eur"),
            "title": "Consular Services Portal (digital.diplo.de/studium) Submission",
            "category": "Visa_Application",
            "qualification_scope": "ALL",
            "milestone_no": 3,
            "steps_json": [
                "Register on digital.diplo.de/studium and complete the interactive questionnaire.",
                "Upload readable A4 scans: valid passport, previous degree certificates & transcripts (mandatory even if marked optional - BR-008), admission letter, financial proof, and travel health insurance.",
                "Await initial visa officer screening before appointment booking.",
            ],
            "process_steps": "Submit online application on digital.diplo.de/studium with all attested degrees/transcripts and financial proof.",
            "is_conditional": False,
            "condition_note": "Requires MOFA Apostille and Financial Proof (Sperrkonto/Scholarship).",
            "estimated_timeline": "Screening + appointment wait varies",
            "validity_notes": "Visa fee: 75 EUR cash in PKR. Remonstration abolished from 1 July 2025 (BR-009).",
            "online_portal_url": "https://digital.diplo.de/studium",
            "source_url": "https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104",
        },
        {
            "proc_id": "embassy_biometrics",
            "authority_id": None,
            "reg_id": None,
            "title": "German Mission Biometrics & Visa Interview",
            "category": "Visa_Appointment",
            "qualification_scope": "ALL",
            "milestone_no": 4,
            "steps_json": [
                "Attend scheduled appointment at your assigned mission (Embassy Islamabad or Consulate General Karachi).",
                "Bring original passport, attested certificates, admission letter, and 75 EUR visa fee in PKR.",
            ],
            "process_steps": "Attend biometrics/interview at assigned German Mission (Islamabad or Karachi).",
            "is_conditional": False,
            "condition_note": "Milestone 4: Pre-Departure & Biometrics.",
            "estimated_timeline": "Appointment date + processing",
            "validity_notes": "Honorary Consuls (Lahore/Quetta) do NOT process student visas (BR-003).",
            "online_portal_url": "https://pakistan.diplo.de/pk-en/vertretungen",
            "source_url": "https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104",
        },
        {
            "proc_id": "pre_departure_health_insurance",
            "authority_id": None,
            "reg_id": None,
            "title": "Travel & German Statutory/Private Health Insurance Setup",
            "category": "Pre_Departure",
            "qualification_scope": "ALL",
            "milestone_no": 4,
            "steps_json": [
                "Obtain incoming travel health insurance covering arrival until university enrollment.",
                "Activate German statutory (e.g., TK/AOK/Barmer) or eligible private student health insurance.",
            ],
            "process_steps": "Arrange incoming travel insurance and German student health insurance.",
            "is_conditional": False,
            "condition_note": "Milestone 4: Pre-Departure.",
            "estimated_timeline": "1 week",
            "validity_notes": "Required for visa issuance and university enrollment.",
            "online_portal_url": "https://www.study-in-germany.de/en/",
            "source_url": "https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104",
        },
    ]
    for proc in procedures:
        db.merge(DocProcedure(**proc))
    db.flush()

    # Procedure DAG dependencies (BR-004, BR-005)
    deps = [
        ("dep_ibcc_hssc_bise", "ibcc_hssc_attestation", "bise_verification", "HARD_BLOCKING", "BISE verification is required before IBCC HSSC attestation (BR-004)."),
        ("dep_mofa_ibcc_hssc", "mofa_apostille", "ibcc_hssc_attestation", "HARD_BLOCKING", "IBCC attestation must precede MOFA Apostille for SSC/HSSC (BR-005)."),
        ("dep_mofa_ibcc_alevel", "mofa_apostille", "ibcc_alevel_equivalence", "HARD_BLOCKING", "IBCC Equivalence must precede MOFA Apostille for O/A-Levels (BR-005)."),
        ("dep_mofa_hec", "mofa_apostille", "hec_degree_attestation", "HARD_BLOCKING", "HEC e-Attestation must precede MOFA Apostille for university degrees (BR-005)."),
        ("dep_visa_mofa", "visa_portal_submission", "mofa_apostille", "HARD_BLOCKING", "Attested educational documents are mandatory for Consular Services Portal submission (BR-008)."),
        ("dep_visa_sperrkonto", "visa_portal_submission", "sperrkonto_setup", "HARD_BLOCKING", "Financial proof (Sperrkonto or official scholarship) is required for visa submission."),
        ("dep_biometrics_visa", "embassy_biometrics", "visa_portal_submission", "HARD_BLOCKING", "Consular Services Portal screening must be completed before mission biometrics."),
    ]
    for dep_id, proc_id, prereq_id, dep_type, reason in deps:
        db.merge(
            ProcedureDep(
                dep_id=dep_id,
                proc_id=proc_id,
                prereq_proc_id=prereq_id,
                dependency_type=dep_type,
                reason=reason,
            )
        )


def seed_database(db: Session | None = None) -> dict[str, int]:
    """Run full idempotent seed into the provided session or a new SessionLocal."""
    own_session = db is None
    session = db or SessionLocal()
    try:
        reg_map = _seed_regulatory_values(session)
        session.flush()

        wb = openpyxl.load_workbook(EXCEL_PATH, read_only=True) if EXCEL_PATH.exists() else None
        uni_rows = _read_excel_sheet(wb, "Universities") if wb else []
        course_rows = _read_excel_sheet(wb, "Courses") if wb else []
        schol_rows = _read_excel_sheet(wb, "Scholarships") if wb else []
        visa_rows = _read_excel_sheet(wb, "Visa_Rules") if wb else []
        pk_doc_rows = _read_excel_sheet(wb, "Pakistan_Documents") if wb else []
        mission_rows = _read_excel_sheet(wb, "Missions_Pakistan") if wb else []
        if wb:
            wb.close()

        top_50_yaml = _load_yaml(TOP_50_YAML)
        curated_yaml = _load_yaml(CURATED_PK_YAML)

        name_to_id = _seed_universities(session, uni_rows, top_50_yaml)
        session.flush()

        courses_added = _seed_courses(session, course_rows, name_to_id)
        schol_count = _seed_scholarships(session, schol_rows)
        _seed_missions_and_visa_rules(session, mission_rows, visa_rows, curated_yaml, reg_map)
        _seed_pk_authorities_and_procedures(session, pk_doc_rows, reg_map)

        session.add(
            AuditLog(
                user_id=None,
                action="SEED_DATABASE",
                target_entity="ALL",
                target_id="navigo_master_data",
                details_json={
                    "universities": len(name_to_id),
                    "courses_added": courses_added,
                    "scholarships": schol_count,
                },
            )
        )
        session.commit()
        return {
            "universities": len(name_to_id),
            "courses_added": courses_added,
            "scholarships": schol_count,
        }
    except Exception:
        session.rollback()
        raise
    finally:
        if own_session:
            session.close()


def main() -> None:
    """Initialize schema and run database seed."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    init_db()
    summary = seed_database()
    logger.info("NAVIGO database seeded successfully: %s", summary)


if __name__ == "__main__":
    main()
