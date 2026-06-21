"""
AGENT 4 — EXPLAINABILITY AGENT (CRITICAL)

Purpose: Transform eligibility decisions into human-readable explanations
         with full traceability to rules and citizen data.
Outputs: Explanation with why_eligible/why_not, rules_matched/failed,
         missing_information, reasoning_trace, and confidence breakdown.

Example:
    >>> agent = ExplainabilityAgent()
    >>> result = await agent.run(
    ...     eligibility_result=snap_result,
    ...     citizen_profile=profile,
    ... )
    >>> result.decision_summary
    'You likely qualify for SNAP food benefits at 94% confidence.'
    >>> len(result.reasoning_trace)
    6
"""
from __future__ import annotations

import json
from .base import BaseAgent
from ..schemas.citizen import CitizenProfile
from ..schemas.eligibility import EligibilityResult
from ..schemas.explainability import Explanation
from ..prompts import EXPLAINABILITY_SYSTEM_PROMPT


class ExplainabilityAgent(BaseAgent[Explanation]):
    name = "explainability_agent"
    output_schema = Explanation
    temperature = 0.15

    def system_prompt(self) -> str:
        return EXPLAINABILITY_SYSTEM_PROMPT

    async def build_user_message(
        self,
        eligibility_result: EligibilityResult,
        citizen_profile: CitizenProfile,
    ) -> str:
        profile_relevant = {
            "household_size": citizen_profile.household_size,
            "annual_income": citizen_profile.annual_income,
            "income_type": citizen_profile.income_type.value if citizen_profile.income_type else None,
            "state": citizen_profile.state_of_residence,
            "citizenship_status": (
                citizen_profile.citizenship_status.value if citizen_profile.citizenship_status else None
            ),
            "age": citizen_profile.age,
            "is_disabled": citizen_profile.is_disabled,
            "has_children": citizen_profile.has_children,
            "is_pregnant": citizen_profile.is_pregnant,
            "is_veteran": citizen_profile.is_veteran,
            "contradictions": citizen_profile.detected_contradictions,
            "confidence_score": citizen_profile.confidence_score,
        }

        return f"""\
# Eligibility decision to explain
{json.dumps(eligibility_result.model_dump(mode='json'), indent=2)}

# Relevant citizen profile data
{json.dumps(profile_relevant, indent=2)}

# Your task
Produce a complete Explanation following your system prompt.

Required sections (every one must be populated unless empty by definition):
1. **decision_summary**: One-sentence plain-language verdict.
2. **why_eligible** / **why_not_eligible**: 3-5 bullets each, citing specific facts.
3. **rules_matched** / **rules_failed**: ALL rules from rules_evaluated, mapped to one or the other.
   Format each: {{"description": "...", "citation": "...", "actual": "...", "threshold": "...", "reason": "..."}}.
4. **missing_information**: For each blocking/non-blocking gap, populate the MissingInformation schema.
5. **reasoning_trace**: 4-7 ReasoningStep entries showing how you arrived at the decision.
   Each step must reference either a rule or a citizen-provided data point.
6. **confidence_factors**: Named factors (key → 0.0-1.0 contribution).
7. **why_confidence_low**: REQUIRED if overall_confidence < 0.85. Be specific and non-blaming.
8. **suggested_followups**: 2-4 questions the citizen could answer to improve confidence.

NEVER fabricate a citation, rule, or data point. If you cannot back up a claim, omit it.
"""
