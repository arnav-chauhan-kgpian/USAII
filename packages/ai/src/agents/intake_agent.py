"""
AGENT 1 — INTAKE AGENT

Purpose: Build a structured CitizenProfile from natural conversation.
Outputs: CitizenProfileDelta + a conversational message + next question hint.

Example:
    >>> agent = IntakeAgent()
    >>> result = await agent.run(
    ...     user_message="I lost my job 2 months ago and I have 2 kids in California.",
    ...     current_profile=CitizenProfile(),
    ...     recent_history=[],
    ... )
    >>> result.profile_delta.state_of_residence
    'CA'
    >>> result.profile_delta.number_of_children
    2
    >>> result.message_to_citizen
    'I'm sorry to hear about the job loss. Are you currently receiving unemployment benefits?'
"""
from __future__ import annotations

import json
from pydantic import BaseModel, Field

from .base import BaseAgent
from ..schemas.citizen import CitizenProfile, CitizenProfileDelta
from ..prompts import INTAKE_SYSTEM_PROMPT, INTAKE_EXTRACTION_PROMPT
from ..tools.profile import calculate_completeness, identify_profile_gaps, detect_contradictions


class IntakeAgentOutput(BaseModel):
    """Combined output: structured extraction + conversational reply."""
    message_to_citizen: str = Field(..., description="Warm, conversational reply (≤3 sentences).")
    profile_delta: CitizenProfileDelta = Field(..., description="Extracted profile updates from this turn.")
    next_question_intent: str | None = Field(
        None,
        description="Which profile field the next question targets (e.g. 'income_type', 'citizenship_status').",
    )
    detected_contradictions: list[str] = Field(default_factory=list)
    intake_complete: bool = Field(False, description="True when profile is sufficient to proceed.")
    rationale: str = Field(..., description="Internal rationale for what was extracted and what to ask next.")


class IntakeAgent(BaseAgent[IntakeAgentOutput]):
    name = "intake_agent"
    output_schema = IntakeAgentOutput

    def system_prompt(self) -> str:
        return INTAKE_SYSTEM_PROMPT

    async def build_user_message(
        self,
        user_message: str,
        current_profile: CitizenProfile,
        recent_history: list[dict[str, str]] | None = None,
    ) -> str:
        recent = recent_history or []
        completeness = calculate_completeness.invoke({"profile": current_profile})
        gaps = identify_profile_gaps.invoke({"profile": current_profile})
        contradictions = detect_contradictions.invoke({"profile": current_profile})

        history_str = "\n".join(
            f"  {h['role']}: {h['content'][:200]}" for h in recent[-6:]
        ) or "  (no prior turns)"

        gap_summary = "\n".join(
            f"  - {g['field']} (importance={g['importance']:.1f}): {g['suggested_question']}"
            for g in gaps[:5]
        ) or "  (no high-priority gaps)"

        return f"""\
# Current citizen profile (JSON)
{json.dumps(current_profile.model_dump(mode='json'), indent=2)}

# Profile completeness
- Overall: {completeness['completeness_pct']}%
- Hard-required fields: {completeness['hard_required_pct']}%
- Has income data: {completeness['has_income_data']}
- Intake complete threshold reached: {completeness['intake_complete']}

# Top profile gaps to fill (ordered by impact)
{gap_summary}

# Detected contradictions
{json.dumps(contradictions) if contradictions else "(none)"}

# Recent conversation
{history_str}

# Latest user message
"{user_message}"

# Your task
1. Extract any new profile information from this user message into `profile_delta`.
   Set fields to None if not mentioned. Use the extraction guidelines from the system prompt.
2. Decide if intake is complete (profile sufficient for eligibility check).
3. If NOT complete, generate a warm, conversational `message_to_citizen` asking ONE follow-up question
   targeting the highest-impact remaining gap.
4. If COMPLETE, generate a transition message: "Great, I have enough — let me check what you qualify for."
5. Note any contradictions you detected and what `next_question_intent` you'd pursue next.

Respond with the IntakeAgentOutput JSON schema.
"""
