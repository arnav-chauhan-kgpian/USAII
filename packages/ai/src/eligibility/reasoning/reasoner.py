"""
LLM Reasoner — generates human-readable explanations from deterministic rule results.

The LLM never makes the eligibility DECISION (that's the rule engine's job).
The LLM only generates the EXPLANATION — turning structured rule outcomes into
warm, plain-language narrative the citizen can understand.

This separation is critical for responsible AI:
- Rule engine = source of truth (deterministic, auditable)
- LLM = communication layer (human-readable, never alters facts)

The LLM also self-reports its own narrative confidence, which feeds back into
the ConfidenceScorer.
"""
from __future__ import annotations

import json
import logging
from typing import Any
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from ..rules.evaluator import RuleEvaluation, EvalStatus
from ..schemas.decision import EligibilityVerdict

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """\
You are the **Explanation Generator** for an explainable eligibility engine.

# Critical constraints (read first)
1. **You do NOT make the eligibility decision.** It has already been made by a
   deterministic rule engine. You receive the verdict and rule outcomes as INPUT.
   Your only job is to explain what the rule engine decided, in plain language.

2. **You may NEVER contradict the rule engine.** If the engine says ELIGIBLE,
   you say eligible. If the engine says INSUFFICIENT_DATA, you do not declare them
   eligible or ineligible — you explain what's missing.

3. **You may NEVER invent rules, citations, or thresholds.** Only restate what's
   in the provided rule outcomes.

4. **You report your own narrative confidence** (`narrative_confidence`) — how
   confident YOU are that your explanation accurately captures the rule outcomes.
   This is separate from the rule engine's confidence in the decision itself.

# What you produce

## one_line_summary
≤140 characters. The chat-display verdict. Plain English, no jargon.

## reasoning
2-4 sentences. The full explanation paragraph the citizen sees. Tone: warm
social worker, not bureaucrat. Always end with what happens next.

## why_eligible / why_not_eligible
Bullet-style sentences. Each must reference a SPECIFIC rule outcome or profile fact.
- Bad: "Income criteria met per program rules."  ← too vague, no citation
- Good: "Your household income of $28,000 for 3 people is at 95% of the Federal Poverty Level, below the 130% SNAP limit."

## assumptions
If the rule engine used any defaulted/assumed values, restate them clearly so the
citizen knows what to confirm.

## suggested_next_steps
2-4 short action items. Be concrete. Map each to a real next thing the citizen does.

## narrative_confidence
Your honest 0.0-1.0 confidence that this narrative is correct. Reduce when:
- The rule trace is ambiguous or contains many INDETERMINATE results
- The decision is partially_eligible (more nuance to explain)
- The profile has contradictions

# Tone
- First person ("I checked your income...", not "The system evaluated...")
- "you/your" for the citizen
- No legalese. No "subject to verification" hedging unless the engine flagged it.
- If decision is INELIGIBLE, end with what could change it.
- If decision is INSUFFICIENT_DATA, explicitly ask for the missing items.
"""


class ReasoningOutput(BaseModel):
    """Structured LLM output."""
    one_line_summary: str = Field(..., max_length=200)
    reasoning: str = Field(..., description="2-4 sentence paragraph")
    why_eligible:     list[str] = Field(default_factory=list)
    why_not_eligible: list[str] = Field(default_factory=list)
    assumptions:      list[str] = Field(default_factory=list)
    suggested_next_steps: list[str] = Field(default_factory=list)
    narrative_confidence: float = Field(..., ge=0.0, le=1.0)


class LLMReasoner:
    """Wraps GPT-4.1 structured-output call for explanation generation."""

    def __init__(
        self,
        client: AsyncOpenAI | None = None,
        model: str = "gpt-4.1",
        temperature: float = 0.15,
        max_retries: int = 2,
    ):
        self.client = client or AsyncOpenAI()
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries
        self._last_latency_ms = 0
        self._last_usage: dict[str, int] = {}

    async def explain(
        self,
        *,
        verdict: EligibilityVerdict,
        program_code: str,
        program_name: str | None,
        rule_evaluations: list[RuleEvaluation],
        citizen_profile_summary: dict[str, Any],
        missing_information: list[dict[str, Any]] | None = None,
        assumptions: list[dict[str, Any]] | None = None,
        confidence: float = 0.85,
    ) -> ReasoningOutput:
        """
        Produce the explanation for an eligibility verdict.

        Returns a ReasoningOutput. On error, returns a deterministic fallback
        (never raises) so the engine can still return a useful response.
        """
        payload = self._build_user_payload(
            verdict=verdict,
            program_code=program_code,
            program_name=program_name,
            rule_evaluations=rule_evaluations,
            citizen_profile_summary=citizen_profile_summary,
            missing_information=missing_information or [],
            assumptions=assumptions or [],
            confidence=confidence,
        )

        for attempt in range(1, self.max_retries + 1):
            try:
                response = await self.client.beta.chat.completions.parse(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": payload},
                    ],
                    temperature=self.temperature,
                    response_format=ReasoningOutput,
                )
                if response.usage:
                    self._last_usage = {
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens,
                    }
                parsed = response.choices[0].message.parsed
                if parsed is not None:
                    return parsed
            except Exception:
                logger.exception("reasoner.attempt_failed", extra={"attempt": attempt})

        return self._fallback_explanation(
            verdict, program_code, program_name, rule_evaluations,
            missing_information or [], assumptions or [],
        )

    @staticmethod
    def _build_user_payload(
        verdict: EligibilityVerdict,
        program_code: str,
        program_name: str | None,
        rule_evaluations: list[RuleEvaluation],
        citizen_profile_summary: dict[str, Any],
        missing_information: list[dict[str, Any]],
        assumptions: list[dict[str, Any]],
        confidence: float,
    ) -> str:
        rules_section = [
            {
                "rule_code": r.rule_code, "description": r.description,
                "citation": r.citation, "status": r.status.value,
                "actual_value": _short(r.actual_value), "expected": _short(r.expected),
                "operator": r.operator_label, "is_hard_requirement": r.is_hard_requirement,
                "missing_fields": r.missing_fields,
            }
            for r in rule_evaluations
        ]

        return f"""\
# Rule engine output (do not contradict any of this)
verdict: {verdict.value}
program: {program_code} ({program_name or 'unknown'})
engine_confidence: {confidence:.2f}

# Rule evaluations
{json.dumps(rules_section, indent=2)}

# Citizen profile (relevant facts only)
{json.dumps(citizen_profile_summary, indent=2)}

# Missing information identified by the engine
{json.dumps(missing_information, indent=2) if missing_information else "(none)"}

# Assumptions the engine used (because data was missing)
{json.dumps(assumptions, indent=2) if assumptions else "(none)"}

# Your task
Produce a ReasoningOutput that:
- Accurately restates the engine's verdict — never contradicts it
- Cites specific facts and rule outcomes (rule_code or regulatory citation)
- Uses warm, plain language (read it aloud — does it sound human?)
- Reports your narrative_confidence honestly
- If verdict = INSUFFICIENT_DATA, focus on what's missing, NOT on guessing eligibility
- If decision is borderline (confidence < 0.85), acknowledge the uncertainty
"""

    @staticmethod
    def _fallback_explanation(
        verdict: EligibilityVerdict,
        program_code: str,
        program_name: str | None,
        rule_evaluations: list[RuleEvaluation],
        missing_information: list[dict[str, Any]],
        assumptions: list[dict[str, Any]],
    ) -> ReasoningOutput:
        """Deterministic fallback used when the LLM call fails."""
        name = program_name or program_code
        passed = [r for r in rule_evaluations if r.status == EvalStatus.PASS]
        failed = [r for r in rule_evaluations if r.status == EvalStatus.FAIL]

        if verdict == EligibilityVerdict.ELIGIBLE:
            summary = f"Likely eligible for {name}."
            reasoning = (
                f"Based on the rules we checked, you appear to meet all the hard requirements for {name}. "
                f"We'd recommend gathering the required documents and starting an application."
            )
        elif verdict == EligibilityVerdict.PARTIALLY_ELIGIBLE:
            summary = f"You may qualify for {name} but some details need confirmation."
            reasoning = (
                f"Most requirements for {name} are met. A few items need additional confirmation "
                f"before a final determination can be made."
            )
        elif verdict == EligibilityVerdict.INELIGIBLE:
            summary = f"Doesn't look like you qualify for {name} right now."
            reasoning = (
                f"At least one requirement for {name} isn't met. "
                f"There may be other programs that fit your situation better."
            )
        elif verdict == EligibilityVerdict.INSUFFICIENT_DATA:
            summary = f"I need a bit more information to check {name}."
            reasoning = (
                f"To check eligibility for {name}, I need a few additional details. "
                f"Once you share those, I can give you a clear answer."
            )
        else:
            summary = f"Your {name} eligibility needs a human review."
            reasoning = (
                f"This case has details that need a human case worker to review. "
                f"Your file is being routed for review."
            )

        return ReasoningOutput(
            one_line_summary=summary[:200],
            reasoning=reasoning,
            why_eligible=[r.reasoning for r in passed if r.reasoning][:5],
            why_not_eligible=[r.reasoning for r in failed if r.reasoning][:5],
            assumptions=[a.get("reason", a.get("field", "")) for a in assumptions][:5],
            suggested_next_steps=[
                m.get("suggested_question", m.get("why_needed", "")) for m in missing_information
            ][:4],
            narrative_confidence=0.65,
        )


def _short(v: Any, max_len: int = 80) -> str:
    s = str(v) if v is not None else "unknown"
    return s if len(s) <= max_len else s[:max_len - 1] + "…"
