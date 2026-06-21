"""
AGENT 6 — HUMAN ESCALATION AGENT

Purpose: Build a complete handoff package for human case worker review
         when AI confidence is insufficient or the case has complications.
Outputs: EscalationPackage with priority, evidence, AI recommendation,
         and questions for the citizen.

Example:
    >>> agent = EscalationAgent()
    >>> package = await agent.run(
    ...     eligibility_result=borderline_result,
    ...     citizen_profile=profile,
    ...     reasoning_trace=trace,
    ... )
    >>> package.priority
    ReviewPriority.MEDIUM
    >>> package.suggested_decision.recommendation
    'approve'
"""
from __future__ import annotations

import json
from datetime import datetime
from .base import BaseAgent
from ..schemas.citizen import CitizenProfile
from ..schemas.eligibility import EligibilityResult
from ..schemas.escalation import EscalationPackage, ReviewPriority, EscalationReason
from ..prompts import ESCALATION_SYSTEM_PROMPT


# Thresholds for auto-classification
CONFIDENCE_URGENT_THRESHOLD  = 0.40
CONFIDENCE_HIGH_THRESHOLD    = 0.55
CONFIDENCE_MEDIUM_THRESHOLD  = 0.70

SLA_BY_PRIORITY = {
    ReviewPriority.URGENT: 4,
    ReviewPriority.HIGH:   12,
    ReviewPriority.MEDIUM: 24,
    ReviewPriority.LOW:    48,
}


class EscalationAgent(BaseAgent[EscalationPackage]):
    name = "escalation_agent"
    output_schema = EscalationPackage
    temperature = 0.1

    def system_prompt(self) -> str:
        return ESCALATION_SYSTEM_PROMPT

    @staticmethod
    def should_escalate(
        eligibility_result: EligibilityResult,
        citizen_profile: CitizenProfile,
        user_requested: bool = False,
    ) -> tuple[bool, list[EscalationReason]]:
        """
        Decide whether escalation is needed and why.

        This is the deterministic gate — the agent itself produces the
        full package only when this returns True.
        """
        reasons: list[EscalationReason] = []

        if user_requested:
            reasons.append(EscalationReason.USER_REQUESTED)

        if eligibility_result.confidence < CONFIDENCE_MEDIUM_THRESHOLD:
            reasons.append(EscalationReason.LOW_CONFIDENCE)

        if citizen_profile.detected_contradictions:
            reasons.append(EscalationReason.CONFLICTING_INFORMATION)

        if eligibility_result.blocking_missing_info:
            reasons.append(EscalationReason.INCOMPLETE_PROFILE)

        if eligibility_result.decision.value == "insufficient_data":
            reasons.append(EscalationReason.INCOMPLETE_PROFILE)

        if (
            eligibility_result.estimated_annual_benefit_usd
            and eligibility_result.estimated_annual_benefit_usd > 12000
            and eligibility_result.confidence < 0.80
        ):
            reasons.append(EscalationReason.HIGH_VALUE_DECISION)

        return len(reasons) > 0, reasons

    @staticmethod
    def classify_priority(reasons: list[EscalationReason], confidence: float) -> ReviewPriority:
        """Deterministic priority assignment based on reasons + confidence."""
        if EscalationReason.SENSITIVE_CASE in reasons:
            return ReviewPriority.URGENT
        if confidence < CONFIDENCE_URGENT_THRESHOLD:
            return ReviewPriority.URGENT
        if (
            EscalationReason.HIGH_VALUE_DECISION in reasons
            or EscalationReason.DOCUMENT_MISMATCH in reasons
            or EscalationReason.CONFLICTING_INFORMATION in reasons
            or confidence < CONFIDENCE_HIGH_THRESHOLD
        ):
            return ReviewPriority.HIGH
        if confidence < CONFIDENCE_MEDIUM_THRESHOLD:
            return ReviewPriority.MEDIUM
        return ReviewPriority.LOW

    async def build_user_message(
        self,
        eligibility_result: EligibilityResult,
        citizen_profile: CitizenProfile,
        reasoning_trace: list[dict] | None = None,
        conversation_id: str | None = None,
        triggering_message_id: str | None = None,
        user_requested: bool = False,
    ) -> str:
        should, reasons = self.should_escalate(eligibility_result, citizen_profile, user_requested)
        if not should:
            raise ValueError("Escalation agent invoked but should_escalate() returned False")

        priority = self.classify_priority(reasons, eligibility_result.confidence)
        sla_hours = SLA_BY_PRIORITY[priority]

        return f"""\
# Pre-classified escalation context
- Reasons detected: {[r.value for r in reasons]}
- Suggested priority: {priority.value}
- Suggested SLA (hours): {sla_hours}
- AI confidence: {eligibility_result.confidence:.2f}
- Eligibility decision: {eligibility_result.decision.value}
- Estimated annual benefit value: ${eligibility_result.estimated_annual_benefit_usd or 0:.0f}

# Eligibility result
{json.dumps(eligibility_result.model_dump(mode='json'), indent=2)}

# Citizen profile snapshot
{json.dumps(citizen_profile.model_dump(mode='json'), indent=2)}

# AI reasoning trace leading to this decision
{json.dumps(reasoning_trace or [], indent=2)}

# Conversation & message context
- conversation_id: {conversation_id}
- triggering_message_id: {triggering_message_id}
- escalated_at_iso: {datetime.utcnow().isoformat()}Z

# Your task
Produce a complete EscalationPackage following your system prompt.

Use the pre-classified reasons/priority/sla above as the baseline — you may adjust
priority UP if you spot something the heuristic missed, but don't lower it.

Critical:
- `one_paragraph_summary` is what the reviewer reads first. Make it concrete and specific.
- `evidence_for_eligibility` and `evidence_against_eligibility` must reference specific
  profile fields, document IDs, or rule codes. No vague claims.
- `conflicting_data_points` must list specific contradictions if any.
- `suggested_decision` is your honest best recommendation. Include risk if wrong.
- `questions_for_citizen` are scripted questions the reviewer should ask if they reach out.

citizen_profile_snapshot and ai_reasoning_trace should be the JSON inputs above.
Set citizen_id to a stable identifier from the profile context if available, else "unknown".
"""
