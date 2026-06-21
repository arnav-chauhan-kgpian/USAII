"""
AGENT 2 — ELIGIBILITY AGENT

Purpose: Determine eligibility across all relevant benefit programs.
Outputs: List of EligibilityResult, one per program.

Example:
    >>> agent = EligibilityAgent()
    >>> result = await agent.run(
    ...     citizen_profile=profile,
    ...     candidate_programs=programs,
    ...     retrieved_rules=rules,
    ... )
    >>> result.results[0].program_code
    'SNAP'
    >>> result.results[0].decision
    EligibilityDecision.ELIGIBLE
    >>> result.results[0].confidence
    0.94
"""
from __future__ import annotations

import json
from pydantic import BaseModel, Field

from .base import BaseAgent
from ..schemas.citizen import CitizenProfile
from ..schemas.eligibility import EligibilityResult
from ..prompts import ELIGIBILITY_SYSTEM_PROMPT
from ..tools.calculations import calculate_fpl_percentage


class EligibilityAgentOutput(BaseModel):
    """Output: per-program eligibility results."""
    results: list[EligibilityResult] = Field(..., description="One result per program evaluated.")
    overall_confidence: float = Field(..., ge=0.0, le=1.0, description="Average confidence across results.")
    programs_eligible_count: int = Field(0, ge=0)
    programs_ineligible_count: int = Field(0, ge=0)
    programs_partially_eligible_count: int = Field(0, ge=0)
    programs_insufficient_data_count: int = Field(0, ge=0)
    requires_human_review: bool = Field(False, description="Set True if any result has confidence < 0.70.")
    review_reason: str | None = None


class EligibilityAgent(BaseAgent[EligibilityAgentOutput]):
    name = "eligibility_agent"
    output_schema = EligibilityAgentOutput
    temperature = 0.0  # Deterministic for eligibility decisions

    def system_prompt(self) -> str:
        return ELIGIBILITY_SYSTEM_PROMPT

    async def build_user_message(
        self,
        citizen_profile: CitizenProfile,
        candidate_programs: list[dict],
        retrieved_rules: dict[str, list[dict]],
    ) -> str:
        # Pre-compute FPL info as a tool-derived fact for the agent
        fpl_info: dict = {}
        if citizen_profile.annual_income is not None and citizen_profile.household_size:
            fpl_info = calculate_fpl_percentage.invoke({
                "annual_income": citizen_profile.annual_income,
                "household_size": citizen_profile.household_size,
                "state_code": citizen_profile.state_of_residence,
            })

        programs_section: list[str] = []
        for prog in candidate_programs:
            rules = retrieved_rules.get(prog["program_code"], [])
            programs_section.append(f"""
## {prog['program_code']} — {prog['program_name']}
Agency: {prog['agency']}
Level: {prog['level']}
Description: {prog.get('description', '')}
Eligibility summary: {prog.get('eligibility_summary', '')}

Retrieved rules ({len(rules)} rules):
{json.dumps(rules, indent=2)}
""")

        return f"""\
# Citizen Profile
{json.dumps(citizen_profile.model_dump(mode='json'), indent=2)}

# Federal Poverty Level Analysis (pre-computed)
{json.dumps(fpl_info, indent=2) if fpl_info else "(insufficient income data to compute FPL%)"}

# Candidate Benefit Programs to Evaluate
{''.join(programs_section)}

# Your task
For EACH program above:
1. Evaluate every retrieved rule against the citizen's profile.
2. Determine the overall decision: ELIGIBLE | PARTIALLY_ELIGIBLE | INELIGIBLE | INSUFFICIENT_DATA.
3. Set confidence based on the system prompt's guidelines.
4. Cite specific rule codes and regulatory citations.
5. If decision is ELIGIBLE and you have enough info, estimate the monthly benefit value.
6. List blocking vs. non-blocking missing information.
7. List required documents the citizen will need to gather if they apply.

Compute summary counts and overall_confidence (mean of per-program confidence).
Set requires_human_review=True if any result has confidence < 0.70 OR
if there are contradictions in the citizen profile that affected the eligibility decision.

Respond with the EligibilityAgentOutput JSON schema.
"""
