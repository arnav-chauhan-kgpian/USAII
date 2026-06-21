"""Tool unit tests."""
from src.tools.calculations import federal_poverty_level, calculate_fpl_percentage, estimate_snap_benefit, estimate_ssi_benefit
from src.tools.profile import calculate_completeness, identify_profile_gaps, detect_contradictions


# ─── Calculations ────────────────────────────────────────────────────────────

def test_fpl_household_1():
    result = federal_poverty_level.invoke({"household_size": 1})
    assert result["annual_usd"] == 15060
    assert result["monthly_usd"] == 1255.0


def test_fpl_household_3():
    result = federal_poverty_level.invoke({"household_size": 3})
    assert result["annual_usd"] == 25820


def test_fpl_extrapolation_for_large_household():
    result = federal_poverty_level.invoke({"household_size": 10})
    expected = 52720 + 2 * 5380
    assert result["annual_usd"] == expected


def test_fpl_alaska_higher():
    base = federal_poverty_level.invoke({"household_size": 3})
    ak = federal_poverty_level.invoke({"household_size": 3, "state_code": "AK"})
    assert ak["annual_usd"] > base["annual_usd"]


def test_fpl_percentage_jane():
    result = calculate_fpl_percentage.invoke({
        "annual_income": 28000, "household_size": 3, "state_code": "CA",
    })
    assert 105 < result["fpl_pct"] < 115


def test_fpl_classification_thresholds():
    low = calculate_fpl_percentage.invoke({"annual_income": 15000, "household_size": 3})
    assert low["classification"] == "at_or_below_fpl"

    mid = calculate_fpl_percentage.invoke({"annual_income": 33000, "household_size": 3})
    assert mid["classification"] == "medicaid_expansion_range"


def test_snap_benefit_estimation():
    result = estimate_snap_benefit.invoke({
        "household_size": 3, "monthly_gross_income": 2333,
    })
    assert 0 < result["estimated_monthly_benefit"] < result["max_allotment"]
    assert "SNAP" in result["explanation"]


def test_snap_benefit_max_for_zero_income():
    result = estimate_snap_benefit.invoke({"household_size": 3, "monthly_gross_income": 0})
    assert result["estimated_monthly_benefit"] == result["max_allotment"]


def test_ssi_individual():
    result = estimate_ssi_benefit.invoke({"is_couple": False, "monthly_countable_income": 0})
    assert result["estimated_monthly_benefit"] == 943


def test_ssi_couple_with_income():
    result = estimate_ssi_benefit.invoke({"is_couple": True, "monthly_countable_income": 200})
    assert result["estimated_monthly_benefit"] == 1215


# ─── Profile tools ───────────────────────────────────────────────────────────

def test_completeness_empty_profile(empty_profile):
    result = calculate_completeness.invoke({"profile": empty_profile})
    assert result["completeness_pct"] == 0.0
    assert result["intake_complete"] is False


def test_completeness_jane(jane_profile):
    result = calculate_completeness.invoke({"profile": jane_profile})
    assert result["completeness_pct"] >= 70
    assert result["intake_complete"] is True


def test_identify_gaps_empty_profile(empty_profile):
    gaps = identify_profile_gaps.invoke({"profile": empty_profile})
    field_names = [g["field"] for g in gaps]
    assert "state_of_residence" in field_names
    assert "household_size" in field_names
    assert gaps[0]["importance"] == 1.0


def test_identify_gaps_jane_no_blocking(jane_profile):
    gaps = identify_profile_gaps.invoke({"profile": jane_profile})
    blocking = [g for g in gaps if g["importance"] == 1.0]
    assert blocking == []


def test_detect_contradictions_clean_profile(jane_profile):
    issues = detect_contradictions.invoke({"profile": jane_profile})
    assert issues == []


def test_detect_contradictions_borderline(borderline_profile):
    issues = detect_contradictions.invoke({"profile": borderline_profile})
    assert any("$22,000" in i or "$30,000" in i for i in issues)
