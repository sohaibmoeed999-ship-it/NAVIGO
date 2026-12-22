"""Personalized 4-Milestone Student Journey Engine (FR-JRN-001, FR-JRN-002, BR-001..BR-008)."""

from __future__ import annotations

from dataclasses import dataclass

from backend.app.services.document_dag import build_conditional_document_dag
from backend.app.services.jurisdiction import resolve_mission_jurisdiction


VALID_CHECKLIST_STATUSES = {
    "PENDING",
    "IN_PROGRESS",
    "COMPLETED",
    "SKIPPED_NOT_APPLICABLE",
}


@dataclass(frozen=True)
class JourneyItemTemplate:
    item_key: str
    milestone_number: int
    milestone_title: str
    title: str
    description: str
    is_conditional: bool
    depends_on_key: str | None = None
    dependency_mode: str = "HARD_BLOCKING"
    status: str = "PENDING"


def generate_journey_templates(
    qualification: str,
    target_degree: str,
    province: str,
    city: str | None = None,
) -> list[JourneyItemTemplate]:
    """Generate conditional 4-milestone checklist items for a student."""
    dag = build_conditional_document_dag(qualification=qualification, target_degree=target_degree)
    mission = resolve_mission_jurisdiction(province=province, city=city)

    items: list[JourneyItemTemplate] = []

    # Milestone 1: Identity & Academic Attestation (from conditional DAG)
    for step in dag["steps"]:
        dep_key = step["depends_on"][0] if step["depends_on"] else None
        is_cond = step["requirement_type"] in {"CONDITIONAL", "ADVISORY"}
        default_status = "SKIPPED_NOT_APPLICABLE" if step["step_key"] == "POLICE_CHARACTER_CERT" else "PENDING"
        items.append(
            JourneyItemTemplate(
                item_key=step["step_key"],
                milestone_number=1,
                milestone_title="Milestone 1: Identity & Academic Attestation",
                title=step["title"],
                description=step["notes"],
                is_conditional=is_cond,
                depends_on_key=dep_key,
                dependency_mode=step["dependency_mode"],
                status=default_status,
            )
        )

    # Milestone 2: University Applications & Admission
    items.extend(
        [
            JourneyItemTemplate(
                item_key="UNI_SHORTLIST_COMPARE",
                milestone_number=2,
                milestone_title="Milestone 2: University Applications & Admission",
                title="Shortlist & Compare Target Programmes (up to 4)",
                description="Use NAVIGO University & Course Explorer to shortlist programmes and verify Bavarian grade & language CEFR fit.",
                is_conditional=False,
                depends_on_key=None,
                dependency_mode="SOFT",
            ),
            JourneyItemTemplate(
                item_key="UNI_SUBMIT_APPLICATION",
                milestone_number=2,
                milestone_title="Milestone 2: University Applications & Admission",
                title="Submit Applications (uni-assist VPD / Direct Portal)",
                description="Submit attested academic documents and language proof before Winter/Summer intake deadlines.",
                is_conditional=False,
                depends_on_key="MOFA_APOSTILLE",
                dependency_mode="HARD_BLOCKING",
            ),
            JourneyItemTemplate(
                item_key="UNI_ADMISSION_LETTER",
                milestone_number=2,
                milestone_title="Milestone 2: University Applications & Admission",
                title="Receive Official Admission Letter (Zulassungsbescheid)",
                description="Upload your official admission letter to the encrypted Document Vault.",
                is_conditional=False,
                depends_on_key="UNI_SUBMIT_APPLICATION",
                dependency_mode="HARD_BLOCKING",
            ),
        ]
    )

    # Milestone 3: Financial Proof & Consular Visa
    items.extend(
        [
            JourneyItemTemplate(
                item_key="FIN_SPERRKONTO_PROOF",
                milestone_number=3,
                milestone_title="Milestone 3: Financial Proof & Consular Visa",
                title="Arrange Visa Financial Proof (Sperrkonto / HEC-DAAD Scholarship)",
                description="Open a Sperrkonto (EUR 992/month = EUR 11,904/year) or secure an eligible HEC/German scholarship (BR-007).",
                is_conditional=False,
                depends_on_key="UNI_ADMISSION_LETTER",
                dependency_mode="SOFT",
            ),
            JourneyItemTemplate(
                item_key="VISA_CSP_PORTAL_UPLOAD",
                milestone_number=3,
                milestone_title="Milestone 3: Financial Proof & Consular Visa",
                title="Register & Upload on Consular Services Portal (digital.diplo.de/studium)",
                description="Mandatory: Upload previous degree certificates & transcripts even if portal fields appear optional (BR-008). Zero APS required (BR-001).",
                is_conditional=False,
                depends_on_key="FIN_SPERRKONTO_PROOF",
                dependency_mode="HARD_BLOCKING",
            ),
            JourneyItemTemplate(
                item_key="VISA_MISSION_APPOINTMENT",
                milestone_number=3,
                milestone_title="Milestone 3: Financial Proof & Consular Visa",
                title=f"Attend Visa Appointment at {mission.mission_name}",
                description=f"Assigned mission: {mission.mission_id}. Visa fee: EUR 75 cash in PKR. Note: Remonstration abolished from 1 July 2025 (BR-009).",
                is_conditional=False,
                depends_on_key="VISA_CSP_PORTAL_UPLOAD",
                dependency_mode="HARD_BLOCKING",
            ),
        ]
    )

    # Milestone 4: Arrival & Residence Legalization
    items.extend(
        [
            JourneyItemTemplate(
                item_key="ARRIVAL_ANMELDUNG",
                milestone_number=4,
                milestone_title="Milestone 4: Arrival & Residence Legalization",
                title="Complete City Registration (Anmeldung) within 14 Days",
                description="Register your German residential address at the local Bürgeramt within 14 days of arrival.",
                is_conditional=False,
                depends_on_key="VISA_MISSION_APPOINTMENT",
                dependency_mode="HARD_BLOCKING",
            ),
            JourneyItemTemplate(
                item_key="ARRIVAL_AUFENTHALTSTITEL",
                milestone_number=4,
                milestone_title="Milestone 4: Arrival & Residence Legalization",
                title="Apply for Student Residence Permit (Aufenthaltstitel § 16b)",
                description="Activate German health insurance and Sperrkonto payouts, then apply for your § 16b residence permit at the Ausländerbehörde.",
                is_conditional=False,
                depends_on_key="ARRIVAL_ANMELDUNG",
                dependency_mode="HARD_BLOCKING",
            ),
        ]
    )

    return items


def compute_progress_percentage(items: list) -> float:
    """Compute completion percentage over active (non-skipped) checklist items."""
    active = [i for i in items if getattr(i, "status", None) != "SKIPPED_NOT_APPLICABLE"]
    if not active:
        return 0.0
    completed = sum(1 for i in active if getattr(i, "status", None) == "COMPLETED")
    return round((completed / len(active)) * 100.0, 1)
