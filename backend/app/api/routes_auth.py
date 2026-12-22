"""Authentication, Onboarding, Profile Export & Deletion Routes (FR-AUTH-001..006)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.api.schemas import (
    DeleteAccountRequest,
    LoginRequest,
    OnboardRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResendOtpRequest,
    ResetPasswordRequest,
    VerifyOtpRequest,
)
from backend.app.db.models import (
    AuthToken,
    ChecklistItem,
    MissionPK,
    User,
    UserDocument,
    UserJourney,
    UserProfile,
    UserShortlist,
)
from backend.app.db.session import get_db
from backend.app.services.config import get_settings
from backend.app.services.journey_engine import compute_progress_percentage, generate_journey_templates
from backend.app.services.jurisdiction import resolve_mission_jurisdiction
from backend.app.services.security import (
    create_access_token,
    generate_otp_code,
    hash_password,
    hash_token,
    is_password_reused,
    validate_password_complexity,
    verify_password,
)
from backend.app.services.vault import delete_vault_object

router = APIRouter(tags=["Auth & Profile"])


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _enforce_otp_rate_limit(db: Session, user_id: str, token_type: str) -> None:
    settings = get_settings()
    one_hour_ago = _utcnow() - timedelta(hours=1)
    recent_count = (
        db.query(AuthToken)
        .filter(
            AuthToken.user_id == user_id,
            AuthToken.token_type == token_type,
            AuthToken.created_at >= one_hour_ago,
        )
        .count()
    )
    if recent_count >= settings.OTP_MAX_REQUESTS_PER_HOUR:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="OTP request rate limit exceeded (max 3 per hour).",
        )


def _issue_otp(db: Session, user_id: str, token_type: str = "OTP") -> str:
    settings = get_settings()
    _enforce_otp_rate_limit(db, user_id, token_type)
    otp = generate_otp_code()
    token = AuthToken(
        user_id=user_id,
        token_hash=hash_token(otp),
        token_type=token_type,
        expires_at=_utcnow() + timedelta(minutes=settings.OTP_TTL_MINUTES),
    )
    db.add(token)
    return otp


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> dict:
    """Register a new student account with Argon2id password hashing and 6-digit OTP."""
    ok, msg = validate_password_complexity(payload.password)
    if not ok:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=msg)

    email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    pwd_hash = hash_password(payload.password)
    user = User(
        email=email,
        password_hash=pwd_hash,
        full_name=payload.full_name.strip(),
        role="STUDENT",
        is_verified=False,
    )
    db.add(user)
    db.flush()

    db.add(
        AuthToken(
            user_id=user.user_id,
            token_hash=pwd_hash,
            token_type="PWD_HISTORY",
        )
    )
    otp = _issue_otp(db, user.user_id, "OTP")
    db.commit()

    resp: dict = {
        "user_id": user.user_id,
        "email": user.email,
        "full_name": user.full_name,
        "is_verified": user.is_verified,
        "message": "Account created. Please verify your email with the 6-digit OTP.",
    }
    if get_settings().ENVIRONMENT != "production":
        resp["dev_otp"] = otp
    return resp


@router.post("/auth/verify-otp")
def verify_otp(payload: VerifyOtpRequest, db: Session = Depends(get_db)) -> dict:
    """Verify 6-digit email OTP (10-minute TTL)."""
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP or email.")

    otp_hash = hash_token(payload.otp_code.strip())
    token = db.scalar(
        select(AuthToken)
        .where(
            AuthToken.user_id == user.user_id,
            AuthToken.token_type == "OTP",
            AuthToken.token_hash == otp_hash,
            AuthToken.used_at.is_(None),
        )
        .order_by(desc(AuthToken.created_at))
    )
    now = _utcnow()
    if not token or (_as_utc(token.expires_at) is not None and _as_utc(token.expires_at) < now):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP.")

    token.used_at = now
    user.is_verified = True
    db.commit()
    return {"message": "Email verified successfully.", "is_verified": True}


@router.post("/auth/resend-otp")
def resend_otp(payload: ResendOtpRequest, db: Session = Depends(get_db)) -> dict:
    """Resend 6-digit OTP (max 3/hour)."""
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        return {"message": "If the account exists, an OTP has been sent."}

    otp = _issue_otp(db, user.user_id, "OTP")
    db.commit()
    resp: dict = {"message": "OTP dispatched."}
    if get_settings().ENVIRONMENT != "production":
        resp["dev_otp"] = otp
    return resp


@router.post("/auth/login")
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> dict:
    """Authenticate user, enforce 5-failure/15-min lockout, and issue HTTP-only JWT cookie."""
    settings = get_settings()
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    now = _utcnow()
    locked_until = _as_utc(user.locked_until)
    if locked_until and locked_until > now:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Account temporarily locked due to repeated failed login attempts. Try again later.",
        )

    if not verify_password(payload.password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= settings.MAX_FAILED_LOGINS:
            user.locked_until = now + timedelta(minutes=settings.LOCKOUT_MINUTES)
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified. Please verify your OTP before logging in.",
        )

    user.failed_login_count = 0
    user.locked_until = None
    db.commit()

    jwt_token = create_access_token(user_id=user.user_id, email=user.email, role=user.role)
    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=jwt_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        max_age=settings.JWT_EXPIRE_MINUTES * 60,
        path="/",
    )
    return {
        "user_id": user.user_id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "access_token": jwt_token,
        "token_type": "bearer",
    }


@router.post("/auth/logout")
def logout(response: Response) -> dict:
    """Clear HTTP-only session cookie."""
    settings = get_settings()
    response.delete_cookie(key=settings.COOKIE_NAME, path="/")
    return {"message": "Logged out successfully."}


@router.post("/auth/request-password-reset")
def request_password_reset(payload: ResendOtpRequest, db: Session = Depends(get_db)) -> dict:
    """Issue a 6-digit password reset OTP."""
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        return {"message": "If the account exists, a reset OTP has been sent."}

    otp = _issue_otp(db, user.user_id, "RESET_OTP")
    db.commit()
    resp: dict = {"message": "Password reset OTP dispatched."}
    if get_settings().ENVIRONMENT != "production":
        resp["dev_otp"] = otp
    return resp


@router.post("/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> dict:
    """Reset password via OTP, rejecting reuse of the last 3 password hashes."""
    settings = get_settings()
    ok, msg = validate_password_complexity(payload.new_password)
    if not ok:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=msg)

    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP or email.")

    otp_hash = hash_token(payload.otp_code.strip())
    token = db.scalar(
        select(AuthToken)
        .where(
            AuthToken.user_id == user.user_id,
            AuthToken.token_type == "RESET_OTP",
            AuthToken.token_hash == otp_hash,
            AuthToken.used_at.is_(None),
        )
        .order_by(desc(AuthToken.created_at))
    )
    now = _utcnow()
    if not token or (_as_utc(token.expires_at) is not None and _as_utc(token.expires_at) < now):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP.")

    history = (
        db.scalars(
            select(AuthToken.token_hash)
            .where(
                AuthToken.user_id == user.user_id,
                AuthToken.token_type == "PWD_HISTORY",
            )
            .order_by(desc(AuthToken.created_at))
            .limit(settings.PASSWORD_HISTORY_LIMIT)
        )
        .all()
    )
    recent_hashes = list(history)
    if user.password_hash not in recent_hashes:
        recent_hashes.insert(0, user.password_hash)

    if is_password_reused(payload.new_password, recent_hashes[: settings.PASSWORD_HISTORY_LIMIT]):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="New password cannot reuse any of your last 3 passwords.",
        )

    new_hash = hash_password(payload.new_password)
    user.password_hash = new_hash
    token.used_at = now
    db.add(
        AuthToken(
            user_id=user.user_id,
            token_hash=new_hash,
            token_type="PWD_HISTORY",
        )
    )
    db.commit()
    return {"message": "Password reset successfully."}


def _serialize_profile(user: User, profile: UserProfile | None, mission: MissionPK | None) -> dict:
    return {
        "user_id": user.user_id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_verified": user.is_verified,
        "profile": (
            {
                "profile_id": profile.profile_id,
                "province": profile.province,
                "city": profile.city,
                "qualification": profile.qualification,
                "target_degree": profile.target_degree,
                "grading_scale": profile.grading_scale,
                "grade_value": profile.grade_value,
                "target_intake": profile.target_intake,
                "mission_id": profile.mission_id,
                "honorary_consul_id": profile.honorary_consul_id,
            }
            if profile
            else None
        ),
        "assigned_mission": (
            {
                "mission_id": mission.mission_id,
                "office_name": mission.office_name,
                "office_type": mission.office_type,
                "city": mission.city,
                "official_url": mission.official_url,
            }
            if mission
            else None
        ),
    }


@router.get("/profile")
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Return authenticated user's profile and assigned German mission."""
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == current_user.user_id))
    mission = db.get(MissionPK, profile.mission_id) if (profile and profile.mission_id) else None
    return _serialize_profile(current_user, profile, mission)


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Update profile fields and re-evaluate mission jurisdiction if province/city changed."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == current_user.user_id))
    if profile:
        if payload.province is not None:
            profile.province = payload.province.strip()
        if payload.city is not None:
            profile.city = payload.city.strip()
        if payload.qualification is not None:
            profile.qualification = payload.qualification.strip()
        if payload.target_degree is not None:
            profile.target_degree = payload.target_degree.strip()
        if payload.grading_scale is not None:
            profile.grading_scale = payload.grading_scale.strip()
        if payload.obtained_grade is not None:
            profile.grade_value = payload.obtained_grade
        if payload.target_intake is not None:
            profile.target_intake = payload.target_intake.strip()

        if payload.province is not None or payload.city is not None:
            try:
                jurisdiction = resolve_mission_jurisdiction(profile.province, profile.city)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
            if db.get(MissionPK, jurisdiction.mission_id):
                profile.mission_id = jurisdiction.mission_id
            profile.honorary_consul_id = jurisdiction.honorary_consul_id

    db.commit()
    mission = db.get(MissionPK, profile.mission_id) if (profile and profile.mission_id) else None
    return _serialize_profile(current_user, profile, mission)


@router.post("/profile/onboard")
def onboard_student(
    payload: OnboardRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Complete onboarding, assign German Mission (BR-002/003), and generate 4-milestone journey."""
    try:
        jurisdiction = resolve_mission_jurisdiction(payload.province, payload.city)
        templates = generate_journey_templates(
            qualification=payload.qualification,
            target_degree=payload.target_degree,
            province=payload.province,
            city=payload.city,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    mission_row = db.get(MissionPK, jurisdiction.mission_id)
    assigned_mission_id = mission_row.mission_id if mission_row else None

    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == current_user.user_id))
    city_val = (payload.city or payload.province).strip()
    if profile:
        profile.province = payload.province.strip()
        profile.city = city_val
        profile.qualification = payload.qualification.strip()
        profile.target_degree = payload.target_degree.strip()
        profile.grading_scale = payload.grading_scale.strip()
        profile.grade_value = payload.obtained_grade
        profile.target_intake = payload.target_intake.strip()
        profile.mission_id = assigned_mission_id
        profile.honorary_consul_id = jurisdiction.honorary_consul_id
    else:
        profile = UserProfile(
            user_id=current_user.user_id,
            province=payload.province.strip(),
            city=city_val,
            qualification=payload.qualification.strip(),
            target_degree=payload.target_degree.strip(),
            grading_scale=payload.grading_scale.strip(),
            grade_value=payload.obtained_grade,
            target_intake=payload.target_intake.strip(),
            mission_id=assigned_mission_id,
            honorary_consul_id=jurisdiction.honorary_consul_id,
        )
        db.add(profile)

    # Create or regenerate journey
    existing_journey = db.scalar(
        select(UserJourney).where(UserJourney.user_id == current_user.user_id)
    )
    if existing_journey:
        db.delete(existing_journey)
        db.flush()

    journey = UserJourney(
        user_id=current_user.user_id,
        active_milestone=1,
        completion_pct=0.0,
    )
    db.add(journey)
    db.flush()

    # Map proc_ids that exist in doc_procedures if seeded; store item_key in description/sort_order
    created_items: list[ChecklistItem] = []
    for idx, tpl in enumerate(templates):
        item = ChecklistItem(
            journey_id=journey.journey_id,
            proc_id=None,
            title=tpl.title,
            description=f"[{tpl.item_key}] {tpl.description}"
            + (f" (Depends on: {tpl.depends_on_key} [{tpl.dependency_mode}])" if tpl.depends_on_key else ""),
            milestone_no=tpl.milestone_number,
            sort_order=idx + 1,
            status=tpl.status,
            is_blocked=bool(tpl.depends_on_key and tpl.dependency_mode == "HARD_BLOCKING"),
            is_conditional=tpl.is_conditional,
        )
        db.add(item)
        created_items.append(item)

    journey.completion_pct = compute_progress_percentage(created_items)
    db.commit()

    return {
        **_serialize_profile(current_user, profile, mission_row),
        "jurisdiction": {
            "mission_id": jurisdiction.mission_id,
            "mission_name": jurisdiction.mission_name,
            "honorary_consul_id": jurisdiction.honorary_consul_id,
            "advisory": jurisdiction.advisory,
        },
        "journey": {
            "journey_id": journey.journey_id,
            "active_milestone": journey.active_milestone,
            "completion_pct": journey.completion_pct,
            "item_count": len(created_items),
        },
    }


@router.get("/profile/export")
def export_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Export student profile, journey checklist, shortlist, and document metadata as JSON (FR-AUTH-006)."""
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == current_user.user_id))
    journey = db.scalar(select(UserJourney).where(UserJourney.user_id == current_user.user_id))
    checklist = (
        db.scalars(
            select(ChecklistItem)
            .where(ChecklistItem.journey_id == journey.journey_id)
            .order_by(ChecklistItem.sort_order)
        ).all()
        if journey
        else []
    )
    shortlists = db.scalars(
        select(UserShortlist).where(UserShortlist.user_id == current_user.user_id)
    ).all()
    docs = db.scalars(
        select(UserDocument).where(UserDocument.user_id == current_user.user_id)
    ).all()

    return {
        "exported_at": _utcnow().isoformat(),
        "user": {
            "user_id": current_user.user_id,
            "email": current_user.email,
            "full_name": current_user.full_name,
            "role": current_user.role,
            "is_verified": current_user.is_verified,
        },
        "profile": (
            {
                "province": profile.province,
                "city": profile.city,
                "qualification": profile.qualification,
                "target_degree": profile.target_degree,
                "grading_scale": profile.grading_scale,
                "grade_value": profile.grade_value,
                "target_intake": profile.target_intake,
                "mission_id": profile.mission_id,
                "honorary_consul_id": profile.honorary_consul_id,
            }
            if profile
            else None
        ),
        "journey": (
            {
                "journey_id": journey.journey_id,
                "active_milestone": journey.active_milestone,
                "completion_pct": journey.completion_pct,
                "items": [
                    {
                        "item_id": c.item_id,
                        "milestone_no": c.milestone_no,
                        "title": c.title,
                        "status": c.status,
                        "is_conditional": c.is_conditional,
                    }
                    for c in checklist
                ],
            }
            if journey
            else None
        ),
        "shortlists": [
            {
                "shortlist_id": s.shortlist_id,
                "university_id": s.university_id,
                "course_id": s.course_id,
                "notes": s.notes,
            }
            for s in shortlists
        ],
        "documents": [
            {
                "doc_id": d.doc_id,
                "doc_category": d.doc_category,
                "standardized_filename": d.standardized_filename,
                "mime_type": d.mime_type,
                "file_size_bytes": d.file_size_bytes,
                "sha256_hash": d.sha256_hash,
                "readiness_status": d.readiness_status,
            }
            for d in docs
        ],
    }


@router.delete("/profile")
def delete_profile(
    payload: DeleteAccountRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Permanently delete user account, DB records, and encrypted vault objects (FR-AUTH-006)."""
    if not verify_password(payload.password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password. Account deletion aborted.",
        )

    docs = db.scalars(
        select(UserDocument).where(UserDocument.user_id == current_user.user_id)
    ).all()
    for doc in docs:
        delete_vault_object(current_user.user_id, doc.s3_key)

    db.delete(current_user)
    db.commit()

    response.delete_cookie(key=get_settings().COOKIE_NAME, path="/")
    return {"message": "Account and all associated vault documents permanently deleted."}
