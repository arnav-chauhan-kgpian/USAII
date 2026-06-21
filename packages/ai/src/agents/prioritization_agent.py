"""
AGENT 3 — BENEFIT PRIORITIZATION AGENT

Purpose: Multi-criteria ranking of eligible benefits.
Outputs: BenefitProgramRanking with composite scores.

Example:
    >>> agent = PrioritizationAgent()
    >>> result = await agent.run(
    ...     eligibility_results=results,
    ...     citizen_profile=profile,
    ...     citizen_goals=["I need food and health insurance"],
    ... )
    >>> result.top_recommendation.program_code
    'SNAP'
    >>> result.total_estimated_annual_value_usd
    14400.0
"""
from __future__ import annotations

import json
from .base import BaseAgent
from ..schemas.citizen import CitizenProfile
from ..schemas.eligibility import EligibilityResult, BenefitProgramRanking
from ..prompts import PRIORITIZATION_SYSTEM_PROMPT


class PrioritizationAgent(BaseAgent[BenefitProgramRanking]):
    name = "prioritization_agent"
    output_schema = BenefitProgramRanking
    temperature = 0.2  # Slight creativity for natural-language strategy

    def system_prompt(self) -> str:
        return PRIORITIZATION_SYSTEM_PROMPT

    async def build_user_message(
        self,
        eligibility_results: list[EligibilityResult],
        citizen_profile: CitizenProfile,
        citizen_goals: list[str] | None = None,
    ) -> str:
        # Filter to programs the citizen could pursue
        rankable = [r for r in eligibility_results if r.eligible]

        if not rankable:
            return (
                "No eligible programs found. Return an empty rankings list, "
                "set total_estimated_annual_value_usd=0, and write overall_strategy "
                "to gently explain that no programs matched and suggest next steps."
            )

        results_json = [r.model_dump(mode='json') for r in rankable]
        goals_str = "\n".join(f"- {g}" for g in (citizen_goals or [])) or "(none stated explicitly)"

        return f"""\
# Citizen Profile (relevant fields)
{json.dumps({
    'household_size': citizen_profile.household_size,
    'state': citizen_profile.state_of_residence,
    'annual_income': citizen_profile.annual_income,
    'income_type': citizen_profile.income_type.value if citizen_profile.income_type else None,
    'is_disabled': citizen_profile.is_disabled,
    'is_pregnant': citizen_profile.is_pregnant,
    'is_veteran': citizen_profile.is_veteran,
    'housing_status': citizen_profile.housing_status.value if citizen_profile.housing_status else None,
    'has_children': citizen_profile.has_children,
    'number_of_children': citizen_profile.number_of_children,
}, indent=2)}

# Stated or inferred citizen goals
{goals_str}

# Eligible Programs to Rank ({len(rankable)} programs)
{json.dumps(results_json, indent=2)}

# Your task
Rank ALL {len(rankable)} programs using the weighted criteria in your system prompt.

For each program:
- Compute the five sub-scores (financial_impact, urgency, ease_of_application, citizen_goal_alignment, approval_likelihood).
- Compute composite_score using the weighted formula.
- Assign rank (1 = top).
- Write `why_this_rank` (one sentence, citizen-facing).
- List `top_factors` — the 2-3 sub-scores that drove the rank most.

Then:
- Identify `top_recommendation` (rank=1).
- Write `overall_strategy` like a trusted advisor (2-3 sentences).
- Sum all estimated_monthly_benefit_usd × 12 → total_estimated_annual_value_usd.

Respond with the BenefitProgramRanking JSON schema.
"""
