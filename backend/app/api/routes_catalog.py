"""Universities, Courses, Shortlists, Side-by-Side Comparison & Scholarships Routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.api.schemas import CompareRequest, ShortlistAddRequest
from backend.app.db.models import (
    AdmissionReq,
    Course,
    Scholarship,
    University,
    User,
    UserShortlist,
)
from backend.app.db.session import get_db

router = APIRouter(tags=["Academic Discovery & Scholarships"])


@router.get("/universities")
def list_universities(
    federal_state: str | None = Query(default=None),
    institution_type: str | None = Query(default=None),
    tuition_free_eu: bool | None = Query(default=None),
    application_route: str | None = Query(default=None),
    search_query: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    """List curated German universities with optional filters (FR-UNI-001)."""
    stmt = select(University)
    if federal_state:
        stmt = stmt.where(University.federal_state.ilike(f"%{federal_state}%"))
    if institution_type:
        stmt = stmt.where(University.institution_type.ilike(f"%{institution_type}%"))
    if tuition_free_eu is not None:
        stmt = stmt.where(University.tuition_free_eu == tuition_free_eu)
    if application_route:
        stmt = stmt.where(University.application_route.ilike(f"%{application_route}%"))
    if search_query:
        q = f"%{search_query.strip()}%"
        stmt = stmt.where(or_(University.name.ilike(q), University.city.ilike(q)))

    all_rows = db.scalars(stmt.order_by(University.name)).all()
    total = len(all_rows)
    items = all_rows[offset : offset + limit]
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [
            {
                "university_id": u.university_id,
                "name": u.name,
                "city": u.city,
                "federal_state": u.federal_state,
                "institution_type": u.institution_type,
                "ownership": u.ownership,
                "tuition_free_eu": u.tuition_free_eu,
                "non_eu_tuition_eur": u.non_eu_tuition_eur,
                "semester_fee_eur": u.semester_fee_eur,
                "english_program_count": u.english_program_count,
                "german_program_count": u.german_program_count,
                "supports_bachelor": u.supports_bachelor,
                "supports_master": u.supports_master,
                "deutschlandstipendium_available": u.deutschlandstipendium_available,
                "application_route": u.application_route,
                "ranking_basis": u.ranking_basis,
                "official_url": u.official_url,
                "source_url": u.source_url,
                "verification_status": u.verification_status,
                "last_verified_at": u.last_verified_at,
            }
            for u in items
        ],
    }


@router.get("/courses")
def list_courses(
    degree_level: str | None = Query(default=None),
    teaching_language: str | None = Query(default=None),
    field_of_study: str | None = Query(default=None),
    university_id: str | None = Query(default=None),
    intake_semesters: str | None = Query(default=None),
    search_query: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    """Search and filter degree programmes (FR-PROG-001)."""
    stmt = select(Course)
    if degree_level:
        stmt = stmt.where(Course.degree_level.ilike(f"%{degree_level}%"))
    if teaching_language:
        stmt = stmt.where(Course.teaching_language.ilike(f"%{teaching_language}%"))
    if field_of_study:
        stmt = stmt.where(Course.field_of_study.ilike(f"%{field_of_study}%"))
    if university_id:
        stmt = stmt.where(Course.university_id == university_id)
    if intake_semesters:
        stmt = stmt.where(Course.intake_semesters.ilike(f"%{intake_semesters}%"))
    if search_query:
        q = f"%{search_query.strip()}%"
        stmt = stmt.where(
            or_(
                Course.program_title.ilike(q),
                Course.university_name.ilike(q),
                Course.field_of_study.ilike(q),
            )
        )

    all_rows = db.scalars(stmt.order_by(Course.program_title)).all()
    total = len(all_rows)
    items = all_rows[offset : offset + limit]
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [
            {
                "course_id": c.course_id,
                "university_id": c.university_id,
                "university_name": c.university_name,
                "program_title": c.program_title,
                "degree_level": c.degree_level,
                "teaching_language": c.teaching_language,
                "field_of_study": c.field_of_study,
                "tuition_note": c.tuition_note,
                "intake_semesters": c.intake_semesters,
                "deadline_summary": c.deadline_summary,
                "eligibility_summary": c.eligibility_summary,
                "official_url": c.official_url,
                "source_url": c.source_url,
                "last_verified_at": c.last_verified_at,
            }
            for c in items
        ],
    }


@router.get("/courses/{course_id}")
def get_course_detail(course_id: str, db: Session = Depends(get_db)) -> dict:
    """Return programme detail, eligibility & admission requirements (FR-PROG-002)."""
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    reqs = db.scalars(select(AdmissionReq).where(AdmissionReq.course_id == course_id)).all()
    uni = db.get(University, course.university_id) if course.university_id else None
    return {
        "course_id": course.course_id,
        "university_id": course.university_id,
        "university_name": course.university_name,
        "program_title": course.program_title,
        "degree_level": course.degree_level,
        "teaching_language": course.teaching_language,
        "field_of_study": course.field_of_study,
        "tuition_note": course.tuition_note,
        "intake_semesters": course.intake_semesters,
        "deadline_summary": course.deadline_summary,
        "eligibility_summary": course.eligibility_summary,
        "official_url": course.official_url,
        "source_url": course.source_url,
        "last_verified_at": course.last_verified_at,
        "university": (
            {
                "name": uni.name,
                "city": uni.city,
                "federal_state": uni.federal_state,
                "non_eu_tuition_eur": uni.non_eu_tuition_eur,
                "application_route": uni.application_route,
            }
            if uni
            else None
        ),
        "admission_requirements": [
            {
                "req_id": r.req_id,
                "min_grade_german": r.min_grade_german,
                "language_cefr": r.language_cefr,
                "uni_assist_required": r.uni_assist_required,
                "notes": r.notes,
            }
            for r in reqs
        ],
    }


@router.get("/shortlists")
def list_shortlists(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """List authenticated student's shortlisted universities and courses (FR-UNI-002)."""
    rows = db.scalars(
        select(UserShortlist).where(UserShortlist.user_id == current_user.user_id)
    ).all()
    items = []
    for s in rows:
        uni = db.get(University, s.university_id)
        course = db.get(Course, s.course_id) if s.course_id else None
        items.append(
            {
                "shortlist_id": s.shortlist_id,
                "university_id": s.university_id,
                "university_name": uni.name if uni else None,
                "course_id": s.course_id,
                "program_title": course.program_title if course else None,
                "notes": s.notes,
                "created_at": s.created_at.isoformat(),
            }
        )
    return {"items": items}


@router.post("/shortlists", status_code=status.HTTP_201_CREATED)
def add_to_shortlist(
    payload: ShortlistAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Add a university or course to the student's shortlist."""
    if not payload.university_id and not payload.course_id:
        raise HTTPException(
            status_code=422, detail="Either university_id or course_id is required."
        )

    uni_id = payload.university_id
    if payload.course_id:
        course = db.get(Course, payload.course_id)
        if not course:
            raise HTTPException(status_code=404, detail="Course not found.")
        uni_id = uni_id or course.university_id

    if not uni_id or not db.get(University, uni_id):
        raise HTTPException(status_code=404, detail="University not found.")

    entry = UserShortlist(
        user_id=current_user.user_id,
        university_id=uni_id,
        course_id=payload.course_id,
        notes=payload.notes,
    )
    db.add(entry)
    db.commit()
    return {
        "shortlist_id": entry.shortlist_id,
        "university_id": entry.university_id,
        "course_id": entry.course_id,
        "notes": entry.notes,
    }


@router.delete("/shortlists/{shortlist_id}")
def remove_from_shortlist(
    shortlist_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Remove an item from the student's shortlist."""
    entry = db.get(UserShortlist, shortlist_id)
    if not entry or entry.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Shortlist entry not found.")
    db.delete(entry)
    db.commit()
    return {"message": "Removed from shortlist."}


@router.post("/shortlists/compare")
def compare_shortlist_items(
    payload: CompareRequest,
    db: Session = Depends(get_db),
) -> dict:
    """Compare up to 4 courses or universities side-by-side (FR-UNI-002)."""
    if len(payload.course_ids) > 4 or len(payload.university_ids) > 4:
        raise HTTPException(status_code=422, detail="At most 4 items may be compared.")

    compared_courses = []
    for cid in payload.course_ids:
        c = db.get(Course, cid)
        if c:
            uni = db.get(University, c.university_id) if c.university_id else None
            compared_courses.append(
                {
                    "course_id": c.course_id,
                    "program_title": c.program_title,
                    "university_name": c.university_name,
                    "degree_level": c.degree_level,
                    "teaching_language": c.teaching_language,
                    "tuition_note": c.tuition_note,
                    "non_eu_tuition_eur": uni.non_eu_tuition_eur if uni else None,
                    "application_route": uni.application_route if uni else None,
                    "intake_semesters": c.intake_semesters,
                    "deadline_summary": c.deadline_summary,
                    "official_url": c.official_url,
                }
            )

    compared_unis = []
    for uid in payload.university_ids:
        u = db.get(University, uid)
        if u:
            compared_unis.append(
                {
                    "university_id": u.university_id,
                    "name": u.name,
                    "city": u.city,
                    "federal_state": u.federal_state,
                    "institution_type": u.institution_type,
                    "non_eu_tuition_eur": u.non_eu_tuition_eur,
                    "semester_fee_eur": u.semester_fee_eur,
                    "application_route": u.application_route,
                    "english_program_count": u.english_program_count,
                    "official_url": u.official_url,
                }
            )

    return {"courses": compared_courses, "universities": compared_unis}


@router.get("/scholarships")
def list_scholarships(
    country_source: str | None = Query(default=None),
    eligible_degrees: str | None = Query(default=None),
    reduces_blocked_account: bool | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> dict:
    """List scholarships with BR-007 visa financial-proof compliance badges (FR-SCHOL-001/002)."""
    stmt = select(Scholarship)
    if country_source:
        stmt = stmt.where(Scholarship.country_source.ilike(f"%{country_source}%"))
    if eligible_degrees:
        stmt = stmt.where(Scholarship.eligible_degrees.ilike(f"%{eligible_degrees}%"))
    if reduces_blocked_account is not None:
        stmt = stmt.where(Scholarship.reduces_blocked_account == reduces_blocked_account)
    if status_filter:
        stmt = stmt.where(Scholarship.status.ilike(f"%{status_filter}%"))

    rows = db.scalars(stmt.order_by(Scholarship.title)).all()
    items = []
    for s in rows:
        qualifies = bool(s.qualifies_for_visa_proof or s.reduces_blocked_account)
        badge = (
            "Accepted for Visa Financial Proof"
            if qualifies
            else "Not Sufficient Alone for Visa Proof — Sperrkonto Required"
        )
        items.append(
            {
                "scholarship_id": s.scholarship_id,
                "title": s.title,
                "provider": s.provider,
                "country_source": s.country_source,
                "eligible_degrees": s.eligible_degrees,
                "monthly_stipend_eur": s.monthly_stipend_eur,
                "covers_health_insurance": s.covers_health_insurance,
                "reduces_blocked_account": s.reduces_blocked_account,
                "qualifies_for_visa_proof": qualifies,
                "visa_proof_badge": badge,
                "visa_proof_note": (
                    "Official HEC/German scholarship accepted for visa financial proof."
                    if qualifies
                    else "Per German Missions Pakistan (BR-007), university-internal scholarships do not replace a Sperrkonto."
                ),
                "application_window": s.application_window,
                "eligibility_summary": s.eligibility_summary,
                "status": s.status,
                "official_url": s.official_url,
                "source_url": s.source_url,
                "last_verified_at": s.last_verified_at,
            }
        )
    return {"total": len(items), "items": items}
