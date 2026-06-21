"""Profile validation & analysis tools."""
from __future__ import annotations

from langchain_core.tools import tool
from ..schemas.citizen import CitizenProfile, ProfileGap


# Hard-required fields by impact tier
HARD_REQUIRED = ["state_of_residence", "household_size", "citizenship_status", "age"]
INCOME_FIELDS = ["annual_income", "monthly_income", "income_type"]
HIGH_VALUE = ["is_disabled", "is_veteran", "housing_status", "marital_status", "is_pregnant", "is_student"]

GAP_QUESTIONS: dict[str, str] = {
    "state_of_residence": "Which state do you live in? (e.g. CA, NY, TX)",
    "household_size":     "How many people, including yourself, live in your home and share food?",
    "citizenship_status": "Are you a US citizen, permanent resident, refugee, or have another status?",
    "age":                "How old are you?",
    "annual_income":      "About how much income does your household receive in a year? A rough number is fine.",
    "monthly_income":     "Roughly how much money comes into your household each month?",
    "income_type":        "Are you currently employed, self-employed, unemployed, retired, or on disability?",
    "is_disabled":        "Do you have a disability that affects your ability to work?",
    "is_veteran":         "Have you ever served in the US military?",
    "housing_status":     "What's your current housing situation — renting, owning, staying with someone, or without stable housing?",
    "is_pregnant":        "Are you currently pregnant?",
    "is_student":         "Are you currently enrolled as a student?",
    "marital_status":     "Are you married, single, divorced, widowed, or separated?",
    "number_of_children": "How many children under 18 live in your household?",
}


def _has_income(profile: CitizenProfile) -> bool:
    return any([profile.annual_income is not None, profile.monthly_income is not None, profile.income_type is not None])


@tool
def calculate_completeness(profile: CitizenProfile) -> dict:
    """
    Calculate profile completeness percentage and identify what's filled in.

    Returns a breakdown by tier (hard-required vs. high-value vs. optional).
    """
    hard_filled = sum(getattr(profile, f) is not None for f in HARD_REQUIRED)
    income_filled = _has_income(profile)
    high_value_filled = sum(getattr(profile, f) is not None for f in HIGH_VALUE)

    hard_pct = (hard_filled / len(HARD_REQUIRED)) * 100
    overall_score = (
        0.45 * (hard_filled / len(HARD_REQUIRED)) +
        0.25 * (1.0 if income_filled else 0.0) +
        0.30 * (high_value_filled / len(HIGH_VALUE))
    ) * 100

    return {
        "completeness_pct": round(overall_score, 1),
        "hard_required_pct": round(hard_pct, 1),
        "has_income_data": income_filled,
        "high_value_fields_filled": high_value_filled,
        "intake_complete": overall_score >= 70 and hard_filled == len(HARD_REQUIRED) and income_filled,
    }


@tool
def identify_profile_gaps(profile: CitizenProfile) -> list[dict]:
    """
    Identify the highest-impact missing fields in the citizen profile.

    Returns gaps ordered by importance (1.0 = blocks all eligibility, 0.0 = optional).
    Use this output to decide what the Intake Agent should ask next.
    """
    gaps: list[ProfileGap] = []

    for field in HARD_REQUIRED:
        if getattr(profile, field) is None:
            gaps.append(ProfileGap(
                field=field,
                importance=1.0,
                suggested_question=GAP_QUESTIONS.get(field, f"Could you tell me your {field.replace('_', ' ')}?"),
                affects_programs=["ALL"],
            ))

    if not _has_income(profile):
        gaps.append(ProfileGap(
            field="annual_income",
            importance=1.0,
            suggested_question=GAP_QUESTIONS["annual_income"],
            affects_programs=["SNAP", "MEDICAID", "TANF", "WIC", "CHIP", "SECTION8", "LIHEAP"],
        ))

    for field in HIGH_VALUE:
        if getattr(profile, field) is None:
            program_map = {
                "is_disabled":   ["SSI", "SSDI", "MEDICAID"],
                "is_veteran":    ["VA_HEALTH", "VA_PENSION"],
                "housing_status":["SECTION8", "LIHEAP"],
                "is_pregnant":   ["WIC", "MEDICAID"],
                "is_student":    ["FAFSA", "SNAP"],
                "marital_status":["SNAP", "MEDICAID", "TANF"],
            }
            gaps.append(ProfileGap(
                field=field,
                importance=0.6,
                suggested_question=GAP_QUESTIONS.get(field, f"Could you tell me your {field.replace('_', ' ')}?"),
                affects_programs=program_map.get(field, []),
            ))

    gaps.sort(key=lambda g: g.importance, reverse=True)
    return [g.model_dump() for g in gaps]


@tool
def detect_contradictions(profile: CitizenProfile) -> list[str]:
    """
    Find internal contradictions in a citizen profile.

    Returns a list of human-readable contradiction descriptions.
    Pydantic validation runs additional checks; this tool can be called
    independently to surface contradictions to other agents.
    """
    issues: list[str] = list(profile.detected_contradictions)

    if profile.household_size is not None and profile.number_of_children is not None:
        if profile.number_of_children >= profile.household_size:
            issues.append(
                f"number_of_children ({profile.number_of_children}) >= household_size "
                f"({profile.household_size}) — no adults?"
            )

    if profile.is_veteran is True and profile.age is not None and profile.age < 17:
        issues.append(f"is_veteran=True but age={profile.age} (minimum military age is 17)")

    if profile.income_type and profile.income_type.value == "employed" and profile.annual_income == 0:
        issues.append("income_type=employed but annual_income=0")

    return list(dict.fromkeys(issues))  # dedupe preserving order


@tool
async def validate_against_documents(profile: CitizenProfile, document_ids: list[str]) -> dict:
    """
    Cross-check profile fields against uploaded document extracted fields.

    Args:
        profile: Current citizen profile.
        document_ids: IDs of uploaded documents to check against.

    Returns:
        {matches: [...], mismatches: [...], unverifiable: [...]}
    """
    # Production wires to documents table; skeleton returns empty.
    return {"matches": [], "mismatches": [], "unverifiable": []}
