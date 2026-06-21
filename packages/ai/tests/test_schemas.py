"""Schema validation & invariant tests."""
import pytest
from src.schemas.citizen import CitizenProfile, CitizenProfileDelta, IncomeType
from src.schemas.eligibility import EligibilityResult, EligibilityDecision


def test_profile_merge_overlays_delta(empty_profile):
    delta = CitizenProfileDelta(state_of_residence="ca", annual_income=28000)
    merged = empty_profile.merge(delta)
    assert merged.state_of_residence == "CA"
    assert merged.annual_income == 28000


def test_profile_merge_preserves_existing_fields(jane_profile):
    delta = CitizenProfileDelta(annual_income=30000)
    merged = jane_profile.merge(delta)
    assert merged.annual_income == 30000
    assert merged.state_of_residence == "CA"
    assert merged.household_size == 3


def test_contradiction_detection_income_mismatch():
    """annual_income should equal ~12 × monthly_income."""
    profile = CitizenProfile(annual_income=50000, monthly_income=2000)
    assert any("annual_income" in c for c in profile.detected_contradictions)


def test_contradiction_detection_pregnant_male():
    profile = CitizenProfile(is_pregnant=True, gender="male")
    assert any("pregnant" in c.lower() for c in profile.detected_contradictions)


def test_no_false_contradictions(jane_profile):
    assert jane_profile.detected_contradictions == []


def test_state_code_uppercased():
    delta = CitizenProfileDelta(state_of_residence="ca")
    assert delta.state_of_residence == "CA"


def test_household_size_bounds():
    with pytest.raises(Exception):
        CitizenProfile(household_size=0)
    with pytest.raises(Exception):
        CitizenProfile(household_size=25)


def test_confidence_score_bounds():
    with pytest.raises(Exception):
        CitizenProfile(confidence_score=1.5)
    with pytest.raises(Exception):
        CitizenProfile(confidence_score=-0.1)


def test_eligibility_result_eligible_flag_consistency(snap_eligible_result):
    assert snap_eligible_result.eligible is True
    assert snap_eligible_result.decision == EligibilityDecision.ELIGIBLE
    assert snap_eligible_result.confidence > 0.85
