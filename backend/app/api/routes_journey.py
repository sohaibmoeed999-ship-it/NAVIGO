"""Personalized 4-Milestone Student Journey & HARD_BLOCKING Checklist Routes (FR-JRN-001/002)."""

from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.api.schemas import ChecklistUpdateRequest
from backend.app.db.models import ChecklistItem, User, UserJourney
from backend.app.db.session import get_db
from backend.app.services.journey_engine import VALID_CHECKLIST_STATUSES, compute_progress_percentage

router = APIRouter(tags=["Personalized Student Journey"])

_KEY_RE = re.compile(r"^\[([A-Z0-9_]+)\]")
_DEP_RE = re.compile(r"\(Depends on:\s*([A-Z0-9_]+)\s*\[(HARD_BLOCKING|SOFT)\]\)")


def _extract_item_key(item: ChecklistItem) -> str | None:
    if not item.description:
        return None
    m = _KEY_RE.search(item.description)
    return m.group(1) if m else None


def _extract_dep(item: ChecklistItem) -> tuple[str | None, str]:
    if not item.description:
        return None, "SOFT"
    m = _DEP_RE.search(item.description)
    if not m:
        return None, "SOFT"
    return m.group(1), m.group(2)


def _serialize_journey(journey: UserJourney, items: list[ChecklistItem]) -> dict:
    milestone_titles = {
        1: "Milestone 1: Identity & Academic Attestation",
        2: "Milestone 2: University Applications & Admission",
        3: "Milestone 3: Financial Proof & Consular Visa",
        4: "Milestone 4: Arrival & Residence Legalization",
    }
    milestones = []
    for m_no in (1, 2, 3, 4):
        m_items = [i for i in items if i.milestone_no == m_no]
        milestones.append(
            {
                "milestone_no": m_no,
                "title": milestone_titles[m_no],
                "items": [
                    {
                        "item_id": i.item_id,
                        "item_key": _extract_item_key(i),
                        "title": i.title,
                        "description": i.description,
                        "milestone_no": i.milestone_no,
                        "sort_order": i.sort_order,
                        "status": i.status,
                        "is_blocked": i.is_blocked,
                        "is_conditional": i.is_conditional,
                    }
                    for i in m_items
                ],
            }
        )
    return {
        "journey_id": journey.journey_id,
        "active_milestone": journey.active_milestone,
        "completion_pct": journey.completion_pct,
        "aps_required": False,
        "milestones": milestones,
    }


@router.get("/journey")
def get_journey(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Return authenticated student's 4-milestone journey checklist."""
    journey = db.scalar(select(UserJourney).where(UserJourney.user_id == current_user.user_id))
    if not journey:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Journey not initialized. Complete onboarding first via POST /api/v1/profile/onboard.",
        )
    items = db.scalars(
        select(ChecklistItem)
        .where(ChecklistItem.journey_id == journey.journey_id)
        .order_by(ChecklistItem.sort_order)
    ).all()
    return _serialize_journey(journey, items)


@router.put("/checklist/{item_id}")
def update_checklist_item(
    item_id: str,
    payload: ChecklistUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Update checklist item status, enforcing HTTP 409 HARD_BLOCKING prerequisites (FR-JRN-002)."""
    target_status = payload.status.strip().upper()
    if target_status not in VALID_CHECKLIST_STATUSES:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid status '{payload.status}'. Allowed: {sorted(VALID_CHECKLIST_STATUSES)}.",
        )

    item = db.get(ChecklistItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found.")

    journey = db.get(UserJourney, item.journey_id)
    if not journey or journey.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized to modify this checklist item.")

    all_items = db.scalars(
        select(ChecklistItem)
        .where(ChecklistItem.journey_id == journey.journey_id)
        .order_by(ChecklistItem.sort_order)
    ).all()
    by_key = {_extract_item_key(i): i for i in all_items if _extract_item_key(i)}

    if target_status == "COMPLETED":
        dep_key, dep_mode = _extract_dep(item)
        if dep_key and dep_mode == "HARD_BLOCKING":
            prereq = by_key.get(dep_key)
            if prereq and prereq.status != "COMPLETED":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "error": "HARD_BLOCKING_PREREQUISITE_UNMET",
                        "message": (
                            f"Cannot complete '{item.title}' before prerequisite "
                            f"'{prereq.title}' is COMPLETED (BR-005)."
                        ),
                        "blocking_items": [
                            {
                                "item_id": prereq.item_id,
                                "item_key": dep_key,
                                "title": prereq.title,
                                "status": prereq.status,
                            }
                        ],
                    },
                )

    item.status = target_status
    item.is_blocked = False

    # Recompute is_blocked across all items
    for other in all_items:
        dep_key, dep_mode = _extract_dep(other)
        if dep_key and dep_mode == "HARD_BLOCKING":
            prereq = by_key.get(dep_key)
            other.is_blocked = bool(prereq and prereq.status != "COMPLETED")
        else:
            other.is_blocked = False

    # Recompute active milestone & completion percentage
    journey.completion_pct = compute_progress_percentage(all_items)
    incomplete_milestones = [
        i.milestone_no
        for i in all_items
        if i.status not in {"COMPLETED", "SKIPPED_NOT_APPLICABLE"}
    ]
    journey.active_milestone = min(incomplete_milestones) if incomplete_milestones else 4

    db.commit()
    return {
        "item": {
            "item_id": item.item_id,
            "title": item.title,
            "status": item.status,
            "is_blocked": item.is_blocked,
        },
        "journey": {
            "journey_id": journey.journey_id,
            "active_milestone": journey.active_milestone,
            "completion_pct": journey.completion_pct,
        },
    }
