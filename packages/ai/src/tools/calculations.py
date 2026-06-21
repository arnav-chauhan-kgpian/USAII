"""Deterministic benefit calculations — used as tools so the LLM doesn't have to do math."""
from __future__ import annotations

from langchain_core.tools import tool


# 2024 Federal Poverty Level (annual, 48 contiguous states + DC)
FPL_2024 = {
    1: 15060, 2: 20440, 3: 25820, 4: 31200,
    5: 36580, 6: 41960, 7: 47340, 8: 52720,
}
FPL_ADDL_PERSON = 5380

# Alaska & Hawaii multipliers (CMS 2024)
FPL_AK_MULT = 1.25
FPL_HI_MULT = 1.15

# SNAP 2024 max allotment (48 states + DC)
SNAP_MAX_ALLOTMENT = {
    1: 291, 2: 535, 3: 766, 4: 973,
    5: 1155, 6: 1386, 7: 1532, 8: 1751,
}
SNAP_ADDL_PERSON = 219

# SSI 2024 federal benefit rate
SSI_INDIVIDUAL_MONTHLY = 943
SSI_COUPLE_MONTHLY     = 1415


@tool
def federal_poverty_level(household_size: int, state_code: str | None = None) -> dict:
    """
    Compute the 2024 Federal Poverty Level (FPL) for a given household size.

    Args:
        household_size: Number of people in household (1-20).
        state_code: Optional. AK and HI use higher FPLs.

    Returns:
        {annual_usd: int, monthly_usd: float, source: str}
    """
    if household_size < 1:
        raise ValueError("household_size must be >= 1")

    if household_size <= 8:
        base = FPL_2024[household_size]
    else:
        base = FPL_2024[8] + (household_size - 8) * FPL_ADDL_PERSON

    if state_code == "AK":
        base = int(base * FPL_AK_MULT)
    elif state_code == "HI":
        base = int(base * FPL_HI_MULT)

    return {
        "annual_usd": base,
        "monthly_usd": round(base / 12, 2),
        "source": "HHS 2024 Federal Poverty Guidelines",
    }


@tool
def calculate_fpl_percentage(annual_income: float, household_size: int, state_code: str | None = None) -> dict:
    """
    Calculate what % of the Federal Poverty Level a household's income represents.

    Used everywhere — most benefit eligibility is gated on FPL%.

    Returns:
        {fpl_pct: float, fpl_annual: int, income_annual: float, classification: str}
    """
    fpl = federal_poverty_level.invoke({"household_size": household_size, "state_code": state_code})
    pct = (annual_income / fpl["annual_usd"]) * 100

    if pct <= 100:    classification = "at_or_below_fpl"
    elif pct <= 138:  classification = "medicaid_expansion_range"
    elif pct <= 185:  classification = "wic_range"
    elif pct <= 200:  classification = "chip_typical_range"
    elif pct <= 400:  classification = "aca_subsidy_range"
    else:             classification = "above_400_fpl"

    return {
        "fpl_pct": round(pct, 1),
        "fpl_annual": fpl["annual_usd"],
        "income_annual": annual_income,
        "classification": classification,
    }


@tool
def estimate_snap_benefit(
    household_size: int,
    monthly_gross_income: float,
    monthly_deductions: float = 0.0,
) -> dict:
    """
    Estimate monthly SNAP benefit amount.

    SNAP formula:
      net_income = gross_income - standard_deduction - earned_income_deduction - other_deductions
      expected_contribution = net_income × 0.30
      benefit = max_allotment - expected_contribution

    Returns:
        {estimated_monthly_benefit: float, max_allotment: int, expected_contribution: float, explanation: str}
    """
    if household_size <= 8:
        max_allot = SNAP_MAX_ALLOTMENT[household_size]
    else:
        max_allot = SNAP_MAX_ALLOTMENT[8] + (household_size - 8) * SNAP_ADDL_PERSON

    # Simplified — production would include actual 2024 standard deductions
    standard_deduction = 198 if household_size <= 3 else 208 if household_size <= 5 else 244
    net_income = max(0.0, monthly_gross_income - standard_deduction - monthly_deductions)
    expected_contribution = net_income * 0.30
    benefit = max(0.0, max_allot - expected_contribution)

    return {
        "estimated_monthly_benefit": round(benefit, 2),
        "max_allotment": max_allot,
        "expected_contribution": round(expected_contribution, 2),
        "explanation": (
            f"For a household of {household_size}, the maximum SNAP allotment is ${max_allot}/month. "
            f"After deductions, your expected contribution is ${expected_contribution:.0f}/month, "
            f"so estimated benefit is ${benefit:.0f}/month."
        ),
    }


@tool
def estimate_ssi_benefit(
    is_couple: bool,
    monthly_countable_income: float,
    state_supplement: float = 0.0,
) -> dict:
    """
    Estimate monthly SSI benefit.

    SSI formula:
      benefit = federal_benefit_rate - countable_income + state_supplement (if any)
    """
    federal_rate = SSI_COUPLE_MONTHLY if is_couple else SSI_INDIVIDUAL_MONTHLY
    benefit = max(0.0, federal_rate - monthly_countable_income + state_supplement)

    return {
        "estimated_monthly_benefit": round(benefit, 2),
        "federal_benefit_rate": federal_rate,
        "state_supplement": state_supplement,
        "explanation": (
            f"Federal SSI rate is ${federal_rate}/month for "
            f"{'a couple' if is_couple else 'an individual'}. "
            f"Less ${monthly_countable_income:.0f} countable income"
            + (f", plus ${state_supplement:.0f} state supplement" if state_supplement else "")
            + f" = ${benefit:.0f}/month."
        ),
    }
