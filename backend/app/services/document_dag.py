"""Conditional Document Procedure DAG Engine (FR-DOC-002, BR-001, BR-004, BR-005, BR-006)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DocumentStep:
    step_key: str
    title: str
    authority: str
    requirement_type: str  # MANDATORY | CONDITIONAL | ADVISORY
    depends_on: list[str] = field(default_factory=list)
    dependency_mode: str = "HARD_BLOCKING"  # HARD_BLOCKING | SOFT
    fee_note: str = ""
    portal_url: str = ""
    notes: str = ""


def normalize_qualification(qualification: str) -> str:
    q = (qualification or "").strip().lower()
    if q in {"hssc", "inter", "intermediate", "fsc", "fa", "ics", "icom", "matric/hssc"}:
        return "HSSC"
    if q in {"o/a-levels", "a-levels", "alevels", "o-levels", "cambridge", "edexcel", "o/a levels"}:
        return "A-LEVELS"
    if q in {"bs", "bs 4-year", "bachelor", "bachelors", "bs_4_year", "undergraduate"}:
        return "BS_4_YEAR"
    if q in {"master", "masters", "ms", "mphil", "postgraduate"}:
        return "MASTER"
    raise ValueError(
        f"Unsupported qualification '{qualification}'. Expected one of: HSSC, A-Levels, BS 4-Year, Master."
    )


def build_conditional_document_dag(
    qualification: str,
    target_degree: str = "Master",
    pcc_requested: bool = False,
    non_english_german_doc: bool = False,
) -> dict:
    """Compute conditional attestation DAG enforcing BR-001, BR-004, BR-005, BR-006."""
    norm_qual = normalize_qualification(qualification)
    steps: list[DocumentStep] = [
        DocumentStep(
            step_key="NADRA_IDENTITY_CHECK",
            title="Verify CNIC / Passport / FRC Name & Date Consistency",
            authority="NADRA Pakistan",
            requirement_type="MANDATORY",
            depends_on=[],
            dependency_mode="SOFT",
            portal_url="https://www.nadra.gov.pk/identityDocument",
            notes="Ensure exact spelling consistency across CNIC, Passport, and all educational certificates before attestation.",
        )
    ]

    if norm_qual == "HSSC":
        steps.extend(
            [
                DocumentStep(
                    step_key="BISE_VERIFICATION",
                    title="BISE / BTE Online Verification (SSC & HSSC)",
                    authority="Respective BISE / Technical Board",
                    requirement_type="MANDATORY",
                    depends_on=["NADRA_IDENTITY_CHECK"],
                    dependency_mode="HARD_BLOCKING",
                    notes="Obtain board verification from your BISE before submitting to IBCC.",
                ),
                DocumentStep(
                    step_key="IBCC_ATTESTATION",
                    title="IBCC Attestation (Matric/SSC & Inter/HSSC)",
                    authority="Inter Boards Coordination Commission (IBCC)",
                    requirement_type="MANDATORY",
                    depends_on=["BISE_VERIFICATION"],
                    dependency_mode="HARD_BLOCKING",
                    fee_note="PKR 1,200 per original certificate/DMC",
                    portal_url="https://attest.ibcc.edu.pk/",
                    notes="Required before MOFA Apostille (BR-004 / BR-005).",
                ),
                DocumentStep(
                    step_key="MOFA_APOSTILLE",
                    title="MOFA Apostille & Document Attestation",
                    authority="Ministry of Foreign Affairs (MOFA) Pakistan",
                    requirement_type="MANDATORY",
                    depends_on=["IBCC_ATTESTATION"],
                    dependency_mode="HARD_BLOCKING",
                    portal_url="https://attestation.mofa.gov.pk/apostille-checklist",
                    notes="HARD_BLOCKING: Cannot proceed until IBCC attestation is completed (BR-005).",
                ),
                DocumentStep(
                    step_key="STUDIENKOLLEG_ADVISORY",
                    title="Studienkolleg / Direct Entry Eligibility Check",
                    authority="German University / uni-assist",
                    requirement_type="ADVISORY",
                    depends_on=["MOFA_APOSTILLE"],
                    dependency_mode="SOFT",
                    portal_url="https://anabin.kmk.org/",
                    notes="HSSC applicants for German Bachelor's programmes typically require 1 year of Studienkolleg (Feststellungsprüfung) or 1 year of recognized university study in Pakistan.",
                ),
            ]
        )
    elif norm_qual == "A-LEVELS":
        steps.extend(
            [
                DocumentStep(
                    step_key="IBCC_EQUIVALENCE",
                    title="IBCC Equivalence Certificate (O-Levels / A-Levels)",
                    authority="Inter Boards Coordination Commission (IBCC)",
                    requirement_type="MANDATORY",
                    depends_on=["NADRA_IDENTITY_CHECK"],
                    dependency_mode="HARD_BLOCKING",
                    fee_note="PKR 1,200 per document (plus equivalence fee)",
                    portal_url="https://attest.ibcc.edu.pk/",
                    notes="British-system O/A-Levels do NOT go through BISE; obtain IBCC Equivalence Certificate directly (BR-004).",
                ),
                DocumentStep(
                    step_key="MOFA_APOSTILLE",
                    title="MOFA Apostille & Document Attestation",
                    authority="Ministry of Foreign Affairs (MOFA) Pakistan",
                    requirement_type="MANDATORY",
                    depends_on=["IBCC_EQUIVALENCE"],
                    dependency_mode="HARD_BLOCKING",
                    portal_url="https://attestation.mofa.gov.pk/apostille-checklist",
                    notes="HARD_BLOCKING: Cannot proceed until IBCC Equivalence is completed (BR-005).",
                ),
            ]
        )
    else:  # BS_4_YEAR or MASTER
        steps.extend(
            [
                DocumentStep(
                    step_key="HEC_ATTESTATION",
                    title="HEC e-Attestation (University Degrees & Transcripts)",
                    authority="Higher Education Commission (HEC) Pakistan",
                    requirement_type="MANDATORY",
                    depends_on=["NADRA_IDENTITY_CHECK"],
                    dependency_mode="HARD_BLOCKING",
                    fee_note="Rs. 3,000 per document",
                    portal_url="https://eservices.hec.gov.pk/",
                    notes="Required before MOFA Apostille for university degrees and transcripts (BR-004 / BR-005).",
                ),
                DocumentStep(
                    step_key="MOFA_APOSTILLE",
                    title="MOFA Apostille & Document Attestation",
                    authority="Ministry of Foreign Affairs (MOFA) Pakistan",
                    requirement_type="MANDATORY",
                    depends_on=["HEC_ATTESTATION"],
                    dependency_mode="HARD_BLOCKING",
                    portal_url="https://attestation.mofa.gov.pk/apostille-checklist",
                    notes="HARD_BLOCKING: Cannot proceed until HEC e-Attestation is completed (BR-005).",
                ),
            ]
        )

    # Conditional Police Character Certificate (BR-006)
    steps.append(
        DocumentStep(
            step_key="POLICE_CHARACTER_CERT",
            title="Police Character Certificate (Conditional — Only If Requested)",
            authority="Provincial Police / ICT Police / PKM",
            requirement_type="MANDATORY" if pcc_requested else "CONDITIONAL",
            depends_on=["NADRA_IDENTITY_CHECK"],
            dependency_mode="SOFT",
            portal_url="https://pkm.punjab.gov.pk/",
            notes=(
                "Requested for your case — obtain from provincial police portal and follow MOFA rules if required."
                if pcc_requested
                else "Not Required by Default (BR-006). Obtain ONLY if explicitly requested by the Consular Services Portal, German mission, or university."
            ),
        )
    )

    # Conditional Sworn Translation / Certified Study Copies
    steps.append(
        DocumentStep(
            step_key="CERTIFIED_COPIES_TRANSLATION",
            title="Certified Study Copies & Sworn Translation",
            authority="German Mission / Sworn Translators in Germany (justiz-dolmetscher.de)",
            requirement_type="MANDATORY" if non_english_german_doc else "CONDITIONAL",
            depends_on=["MOFA_APOSTILLE"],
            dependency_mode="SOFT",
            portal_url="https://pakistan.diplo.de/pk-en/service/legal-uess-1680522",
            notes=(
                "Non-English/German documents require sworn translation (no sworn translators in Pakistan; use justiz-dolmetscher.de). "
                "German missions certify up to 4 sets/day of study copies (1 set free with university admission/email proof)."
            ),
        )
    )

    return {
        "qualification": norm_qual,
        "target_degree": target_degree,
        "aps_required": False,
        "aps_notice": "Pakistan has NO APS (Akademische Prüfstelle) office. APS certification is NOT required for Pakistani applicants (BR-001).",
        "steps": [
            {
                "step_key": s.step_key,
                "title": s.title,
                "authority": s.authority,
                "requirement_type": s.requirement_type,
                "depends_on": s.depends_on,
                "dependency_mode": s.dependency_mode,
                "fee_note": s.fee_note,
                "portal_url": s.portal_url,
                "notes": s.notes,
            }
            for s in steps
        ],
    }
