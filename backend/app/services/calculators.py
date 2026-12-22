"""Financial & Grade Calculators (FR-FIN-001, FR-FIN-002, BR-007, BR-011, BR-012, BR-013)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BavarianGradeResult:
    exact_grade: float
    rounded_grade: float
    classification: str
    formula_used: str


@dataclass(frozen=True)
class SperrkontoResult:
    duration_months: int
    monthly_rate_eur: float
    annual_rate_eur: float
    gross_required_eur: float
    qualifying_scholarship_deduction_eur: float
    net_required_eur: float
    effective_from: str
    source_url: str
    attestation_fee_note: str
    neutrality_disclaimer: str
    providers: list[dict[str, str]]
    scholarship_warning: str | None


NEUTRAL_SPERRKONTO_PROVIDERS = [
    {
        "name": "Coracle",
        "type": "Digital Blocked Account Provider",
        "notes": "Recognized blocked account provider; check current setup/monthly fees on official portal.",
    },
    {
        "name": "Deutsche Bank",
        "type": "Traditional German Bank",
        "notes": "Requires signature attestation at German Embassy Islamabad, Consulate General Karachi, or Honorary Consul Lahore.",
    },
    {
        "name": "Expatrio",
        "type": "Digital Blocked Account Provider",
        "notes": "Recognized blocked account provider; offers authority login/verification code.",
    },
    {
        "name": "Fintiba",
        "type": "Digital Blocked Account Provider",
        "notes": "Recognized blocked account provider; offers authority login/verification code.",
    },
]


def classify_german_grade(grade: float) -> str:
    """Classify German grade per BR-013."""
    rounded = round(grade, 1)
    if rounded <= 1.5:
        return "Sehr gut"
    if rounded <= 2.5:
        return "Gut"
    if rounded <= 3.5:
        return "Befriedigend"
    return "Ausreichend"


def calculate_bavarian_grade(
    obtained_grade: float,
    max_grade: float,
    min_passing_grade: float,
) -> BavarianGradeResult:
    """Compute German grade using Modified Bavarian Formula and clamp to [1.0, 4.0]."""
    if max_grade <= min_passing_grade:
        raise ValueError("max_grade must be strictly greater than min_passing_grade.")
    if obtained_grade < min_passing_grade or obtained_grade > max_grade:
        raise ValueError(
            f"obtained_grade ({obtained_grade}) must be between min_passing_grade "
            f"({min_passing_grade}) and max_grade ({max_grade})."
        )

    raw_grade = 1.0 + 3.0 * ((max_grade - obtained_grade) / (max_grade - min_passing_grade))
    clamped = max(1.0, min(4.0, raw_grade))
    exact = round(clamped, 2)
    rounded = round(clamped, 1)
    classification = classify_german_grade(clamped)

    return BavarianGradeResult(
        exact_grade=exact,
        rounded_grade=rounded,
        classification=classification,
        formula_used=f"1 + 3 * ({max_grade} - {obtained_grade}) / ({max_grade} - {min_passing_grade})",
    )


def calculate_sperrkonto(
    duration_months: int = 12,
    monthly_scholarship_eur: float = 0.0,
    scholarship_qualifies_for_visa: bool = False,
    monthly_rate_eur: float = 992.0,
    effective_from: str = "2025-01-01",
    source_url: str = "https://pakistan.diplo.de/pk-en/service/2-study-visa-seite-1676104",
    attestation_fee_eur: float = 25.0,
) -> SperrkontoResult:
    """Compute required Sperrkonto deposit enforcing BR-007, BR-011, and BR-012."""
    if duration_months < 1 or duration_months > 12:
        raise ValueError("duration_months must be between 1 and 12.")
    if monthly_scholarship_eur < 0:
        raise ValueError("monthly_scholarship_eur cannot be negative.")

    gross_required = round(duration_months * monthly_rate_eur, 2)
    annual_rate = round(12 * monthly_rate_eur, 2)

    scholarship_warning: str | None = None
    if scholarship_qualifies_for_visa:
        deduction = round(monthly_scholarship_eur * duration_months, 2)
        net_required = round(max(0.0, gross_required - deduction), 2)
    else:
        deduction = 0.0
        net_required = gross_required
        if monthly_scholarship_eur > 0:
            scholarship_warning = (
                "Per German Missions Pakistan rules (BR-007), only HEC-awarded Pakistani "
                "scholarships or official German/DAAD scholarships reduce the Sperrkonto "
                "requirement. University-internal scholarships cannot replace blocked-account proof."
            )

    return SperrkontoResult(
        duration_months=duration_months,
        monthly_rate_eur=round(monthly_rate_eur, 2),
        annual_rate_eur=annual_rate,
        gross_required_eur=gross_required,
        qualifying_scholarship_deduction_eur=deduction,
        net_required_eur=net_required,
        effective_from=effective_from,
        source_url=source_url,
        attestation_fee_note=(
            f"If using a traditional bank form requiring signature attestation at a German mission, "
            f"an attestation fee of EUR {attestation_fee_eur:.0f} (~PKR 5,400 exact cash) applies."
        ),
        neutrality_disclaimer=(
            "NAVIGO lists recognized Sperrkonto providers alphabetically and neutrally without "
            "commercial ranking, affiliate links, or paid promotion (BR-012)."
        ),
        providers=NEUTRAL_SPERRKONTO_PROVIDERS,
        scholarship_warning=scholarship_warning,
    )
