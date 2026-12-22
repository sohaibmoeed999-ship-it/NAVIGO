"""German Mission Jurisdiction Mapping (BR-002, BR-003)."""

from __future__ import annotations

from dataclasses import dataclass


ISLAMABAD_PROVINCES = {
    "ict",
    "islamabad",
    "islamabad capital territory",
    "punjab",
    "kp",
    "kpk",
    "khyber pakhtunkhwa",
    "gb",
    "gilgit-baltistan",
    "gilgit baltistan",
    "ajk",
    "azad jammu & kashmir",
    "azad jammu and kashmir",
    "azad kashmir",
}

KARACHI_PROVINCES = {
    "sindh",
    "balochistan",
}

LAHORE_DIVISIONS = {"lahore", "sargodha"}


@dataclass(frozen=True)
class JurisdictionAssignment:
    mission_id: str
    mission_name: str
    honorary_consul_id: str | None
    advisory: str | None


def resolve_mission_jurisdiction(
    province: str,
    city: str | None = None,
) -> JurisdictionAssignment:
    """Map Pakistani province/city to competent German Mission per BR-002 and BR-003."""
    norm_prov = (province or "").strip().lower()
    norm_city = (city or "").strip().lower()

    if norm_prov in KARACHI_PROVINCES or norm_city in {"karachi", "hyderabad", "sukkur", "quetta", "gwadar"}:
        honorary_id = "DE-PAK-QUETTA-HC" if (norm_prov == "balochistan" or norm_city == "quetta") else None
        advisory = None
        if honorary_id:
            advisory = (
                "Quetta Honorary Consul is flagged 'Verification Required'. "
                "Please contact German Consulate General Karachi for student visas and blocked-account matters."
            )
        return JurisdictionAssignment(
            mission_id="DE-PAK-KARACHI-CG",
            mission_name="Consulate General of the Federal Republic of Germany, Karachi",
            honorary_consul_id=honorary_id,
            advisory=advisory,
        )

    if norm_prov in ISLAMABAD_PROVINCES or norm_city in {
        "islamabad",
        "rawalpindi",
        "lahore",
        "faisalabad",
        "multan",
        "sargodha",
        "peshawar",
        "abbottabad",
        "gilgit",
        "muzaffarabad",
    }:
        honorary_id = "DE-PAK-LAHORE-HC" if norm_city in LAHORE_DIVISIONS else None
        advisory = None
        if honorary_id:
            advisory = (
                "German Honorary Consul Lahore serves Lahore and Sargodha divisions ONLY for "
                "blocked-account signature attestations and certified study copies. "
                "No visas, passports, marriage documents, or German translation attestations are processed there."
            )
        return JurisdictionAssignment(
            mission_id="DE-PAK-ISLAMABAD-EMB",
            mission_name="Embassy of the Federal Republic of Germany, Islamabad",
            honorary_consul_id=honorary_id,
            advisory=advisory,
        )

    raise ValueError(
        f"Unrecognized province/city for jurisdiction mapping: province='{province}', city='{city}'. "
        "Valid provinces: ICT, Punjab, KP, Gilgit-Baltistan, AJK, Sindh, Balochistan."
    )
