"""Shared test fixtures."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock
import pytest

from src.schemas.citizen import CitizenProfile, IncomeType, CitizenshipStatus, HousingStatus, MaritalStatus
from src.schemas.eligibility import (
    EligibilityResult, EligibilityDecision, RuleEvaluation,
)


# ─── Profile fixtures ────────────────────────────────────────────────────────

@pytest.fixture
def empty_profile() -> CitizenProfile:
    return CitizenProfile()


@pytest.fixture
def jane_profile() -> CitizenProfile:
    """Jane Doe — single mother of 2 in CA, lost job."""
    return CitizenProfile(
        first_name="Jane",
        last_name="Doe",
        age=34,
        state_of_residence="CA",
        zip_code="90210",
        household_size=3,
        marital_status=MaritalStatus.SINGLE,
        number_of_children=2,
        has_children=True,
        annual_income=28000.0,
        monthly_income=2333.33,
        income_type=IncomeType.UNEMPLOYED,
        citizenship_status=CitizenshipStatus.US_CITIZEN,
        housing_status=HousingStatus.RENTED,
        is_disabled=False,
        is_veteran=False,
        is_pregnant=False,
        profile_completeness_pct=88.0,
        confidence_score=0.92,
    )


@pytest.fixture
def borderline_profile() -> CitizenProfile:
    """Borderline case — mixed income, should trigger escalation."""
    return CitizenProfile(
        first_name="Robert",
        age=42,
        state_of_residence="TX",
        household_size=2,
        annual_income=22000.0,
        income_type=IncomeType.MIXED,
        citizenship_status=CitizenshipStatus.US_CITIZEN,
        housing_status=HousingStatus.RENTED,
        profile_completeness_pct=75.0,
        confidence_score=0.6,
        detected_contradictions=["annual_income reported as $22,000 but pay stub shows $30,000 YTD through October"],
    )


# ─── Eligibility fixtures ────────────────────────────────────────────────────

@pytest.fixture
def snap_eligible_result() -> EligibilityResult:
    return EligibilityResult(
        benefit_id="b_snap_001",
        program_code="SNAP",
        program_name="Supplemental Nutrition Assistance Program",
        agency="USDA Food and Nutrition Service",
        decision=EligibilityDecision.ELIGIBLE,
        eligible=True,
        confidence=0.94,
        rules_evaluated=[
            RuleEvaluation(
                rule_code="SNAP_GROSS_INCOME",
                rule_description="Gross income ≤ 130% FPL",
                citation="7 CFR 273.9(a)",
                passed=True,
                actual_value="95% FPL",
                threshold="130% FPL",
                confidence=0.95,
            ),
            RuleEvaluation(
                rule_code="SNAP_CITIZENSHIP",
                rule_description="US citizen or qualified non-citizen",
                citation="7 CFR 273.4",
                passed=True,
                actual_value="US Citizen",
                threshold="Qualified",
                confidence=0.99,
            ),
        ],
        rules_passed_count=2,
        rules_failed_count=0,
        one_line_summary="Likely eligible for SNAP — $586/month estimated.",
        detailed_reasoning="Household income of $28,000 for 3 people is at 95% FPL, below the 130% threshold.",
        estimated_monthly_benefit_usd=586.0,
        estimated_annual_benefit_usd=7032.0,
        required_documents=["proof_of_income", "government_id", "utility_bill"],
    )


@pytest.fixture
def borderline_eligibility_result() -> EligibilityResult:
    return EligibilityResult(
        benefit_id="b_medicaid_001",
        program_code="MEDICAID",
        program_name="Medicaid",
        agency="CMS",
        decision=EligibilityDecision.PARTIALLY_ELIGIBLE,
        eligible=True,
        confidence=0.58,
        one_line_summary="Borderline — income source verification needed.",
        detailed_reasoning="Mixed income sources prevent confident determination.",
        blocking_missing_info=["Verified self-employment income for 2024"],
    )


# ─── OpenAI mock ─────────────────────────────────────────────────────────────

@pytest.fixture
def mock_openai_client():
    """Return a MagicMock that mimics AsyncOpenAI for unit tests without API calls."""
    client = MagicMock()
    client.beta = MagicMock()
    client.beta.chat = MagicMock()
    client.beta.chat.completions = MagicMock()
    client.beta.chat.completions.parse = AsyncMock()
    client.embeddings = MagicMock()
    client.embeddings.create = AsyncMock()
    return client
