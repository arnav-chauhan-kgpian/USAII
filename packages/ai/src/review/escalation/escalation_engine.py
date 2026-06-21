"""
EscalationEngine — deterministic gate that decides whether a case goes to human review.

Pure Python — no LLM. The decision is auditable, testable, and reproducible.

Decisions:
    should_escalate()           → bool + reasons + context
    determine_review_tier()     → AUTO_APPROVE | SOFT_REVIEW | HARD_REVIEW
    assign_priority()           → LOW | MEDIUM | HIGH | URGENT
    estimate_review_time()      → minutes a typical reviewer needs
    estimate_sla_hours()        → time budget for the case
    required_reviewer_skills()  → list of skill tags for routing
"""
from __future__ import annotations

import logging
from typing import Any
from pydantic import BaseModel, Field

from ..schemas.review import (
    ReviewTier, ReviewPriority, EscalationReason, ReviewerSkill,
)

logger = logging.getLogger(__name__)


# ─── Thresholds ──────────────────────────────────────────────────────────────

CONFIDENCE_AUTO_APPROVE_THRESHOLD = 0.85
CONFIDENCE_SOFT_REVIEW_THRESHOLD  = 0.60

CONFIDENCE_URGENT_THRESHOLD       = 0.40
CONFIDENCE_HIGH_THRESHOLD         = 0.55

HIGH_VALUE_ANNUAL_USD             = 12_000
BORDERLINE_INCOME_BUFFER_PCT      = 0.05    # within 5% of FPL-based threshold

OCR_UNCERTAINTY_THRESHOLD         = 0.70    # any uploaded doc with OCR < this triggers escalation

# SLA hours per priority
SLA_BY_PRIORITY: dict[ReviewPriority, int] = {
    ReviewPriority.URGENT: 4,
    ReviewPriority.HIGH:   12,
    ReviewPriority.MEDIUM: 24,
    ReviewPriority.LOW:    48,
}


# ─── Output schema ───────────────────────────────────────────────────────────

class EscalationDecision(BaseModel):
    """Deterministic decision about whether and how to escalate."""
    should_escalate: bool
    tier: ReviewTier
    priority: ReviewPriority
    reasons: list[EscalationReason] = Field(default_factory=list)
    sla_hours: int = Field(..., ge=1)
    estimated_review_minutes: int = Field(..., ge=1)
    required_skills: list[ReviewerSkill] = Field(default_factory=list)
    rationale: str = Field(..., description="Plain-language summary of the routing decision")


# ─── The engine ──────────────────────────────────────────────────────────────

class EscalationEngine:
    """
    Decides escalation tier, priority, and SLA from structured inputs.

    All thresholds are configurable; defaults are calibrated against the
    eligibility test suite.
    """

    def __init__(
        self,
        auto_approve_threshold: float = CONFIDENCE_AUTO_APPROVE_THRESHOLD,
        soft_review_threshold:  float = CONFIDENCE_SOFT_REVIEW_THRESHOLD,
        urgent_threshold:       float = CONFIDENCE_URGENT_THRESHOLD,
        high_threshold:         float = CONFIDENCE_HIGH_THRESHOLD,
        ocr_threshold:          float = OCR_UNCERTAINTY_THRESHOLD,
        high_value_annual_usd:  float = HIGH_VALUE_ANNUAL_USD,
        borderline_buffer_pct:  float = BORDERLINE_INCOME_BUFFER_PCT,
    ):
        self.auto_approve_t = auto_approve_threshold
        self.soft_review_t  = soft_review_threshold
        self.urgent_t       = urgent_threshold
        self.high_t         = high_threshold
        self.ocr_t          = ocr_threshold
        self.high_value     = high_value_annual_usd
        self.borderline     = borderline_buffer_pct

    # ─── Main entry point ────────────────────────────────────────────────────

    def decide(
        self,
        *,
        ai_confidence: float,
        program_code: str | None = None,
        verdict: str | None = None,
        contradictions: list[Any] | None = None,
        ocr_confidences: dict[str, float] | None = None,
        missing_critical_documents: list[str] | None = None,
        borderline_fields: list[Any] | None = None,
        estimated_annual_benefit_usd: float | None = None,
        sensitive_case_flags: list[str] | None = None,
        citizen_requested_human: bool = False,
        is_appeal: bool = False,
    ) -> EscalationDecision:
        """
        Decide tier + priority + SLA + required skills.

        All inputs are optional — the engine works on whatever signals are available.
        """
        reasons = self._collect_reasons(
            ai_confidence=ai_confidence,
            contradictions=contradictions or [],
            ocr_confidences=ocr_confidences or {},
            missing_critical_documents=missing_critical_documents or [],
            borderline_fields=borderline_fields or [],
            estimated_annual_benefit_usd=estimated_annual_benefit_usd,
            sensitive_case_flags=sensitive_case_flags or [],
            citizen_requested_human=citizen_requested_human,
            is_appeal=is_appeal,
        )

        tier = self.determine_review_tier(
            ai_confidence=ai_confidence,
            has_reasons=len(reasons) > 0,
            citizen_requested_human=citizen_requested_human,
            is_appeal=is_appeal,
        )

        priority = self.assign_priority(
            tier=tier, ai_confidence=ai_confidence, reasons=reasons,
            estimated_annual_benefit_usd=estimated_annual_benefit_usd,
        )

        sla = self.estimate_sla_hours(priority)
        review_minutes = self.estimate_review_time(
            tier=tier, reasons=reasons,
            contradiction_count=len(contradictions or []),
            doc_count=len(ocr_confidences or {}),
        )
        skills = self.required_reviewer_skills(
            program_code=program_code, reasons=reasons, tier=tier,
        )

        should_esc = tier != ReviewTier.AUTO_APPROVE
        rationale = self._build_rationale(
            tier=tier, priority=priority, reasons=reasons,
            confidence=ai_confidence, sla=sla,
        )

        return EscalationDecision(
            should_escalate=should_esc,
            tier=tier,
            priority=priority,
            reasons=reasons,
            sla_hours=sla,
            estimated_review_minutes=review_minutes,
            required_skills=skills,
            rationale=rationale,
        )

    # Backwards-compatible alias
    def should_escalate(self, **kwargs: Any) -> EscalationDecision:
        return self.decide(**kwargs)

    # ─── Reason collection ───────────────────────────────────────────────────

    def _collect_reasons(
        self,
        *,
        ai_confidence: float,
        contradictions: list[Any],
        ocr_confidences: dict[str, float],
        missing_critical_documents: list[str],
        borderline_fields: list[Any],
        estimated_annual_benefit_usd: float | None,
        sensitive_case_flags: list[str],
        citizen_requested_human: bool,
        is_appeal: bool,
    ) -> list[EscalationReason]:
        reasons: list[EscalationReason] = []

        if ai_confidence < self.soft_review_t:
            reasons.append(EscalationReason.LOW_CONFIDENCE)

        if contradictions:
            blocking = sum(
                1 for c in contradictions
                if (isinstance(c, dict) and c.get("severity") == "blocking")
                or getattr(c, "severity", None) == "blocking"
            )
            if blocking > 0:
                reasons.append(EscalationReason.CONTRADICTORY_INFO)
            else:
                # Even non-blocking contradictions worth noting if they touch profile↔doc
                reasons.append(EscalationReason.DOC_PROFILE_MISMATCH)

        if missing_critical_documents:
            reasons.append(EscalationReason.MISSING_CRITICAL_DOCS)

        if borderline_fields:
            for field in borderline_fields:
                name = field.get("field") if isinstance(field, dict) else getattr(field, "field", "")
                if name and "income" in name.lower():
                    reasons.append(EscalationReason.BORDERLINE_INCOME)
                    break

        if ocr_confidences and any(c < self.ocr_t for c in ocr_confidences.values()):
            reasons.append(EscalationReason.OCR_UNCERTAINTY)

        if (
            estimated_annual_benefit_usd is not None
            and estimated_annual_benefit_usd > self.high_value
            and ai_confidence < 0.80
        ):
            reasons.append(EscalationReason.HIGH_VALUE_DECISION)

        if sensitive_case_flags:
            reasons.append(EscalationReason.SENSITIVE_CASE)

        if citizen_requested_human:
            reasons.append(EscalationReason.CITIZEN_REQUESTED)

        if is_appeal:
            reasons.append(EscalationReason.POLICY_EXCEPTION)

        # Dedupe while preserving order
        seen: set[EscalationReason] = set()
        unique: list[EscalationReason] = []
        for r in reasons:
            if r not in seen:
                seen.add(r)
                unique.append(r)
        return unique

    # ─── Tier determination ──────────────────────────────────────────────────

    def determine_review_tier(
        self,
        *,
        ai_confidence: float,
        has_reasons: bool,
        citizen_requested_human: bool = False,
        is_appeal: bool = False,
    ) -> ReviewTier:
        """
        Decide AUTO_APPROVE / SOFT_REVIEW / HARD_REVIEW.

        Rules:
        - Citizen requested human OR appeal → at least SOFT_REVIEW.
        - confidence < 0.60 → HARD_REVIEW.
        - 0.60 ≤ confidence < 0.85 → SOFT_REVIEW.
        - confidence ≥ 0.85 AND no escalation reasons → AUTO_APPROVE.
        - confidence ≥ 0.85 BUT has reasons → SOFT_REVIEW (high confidence
          isn't enough if there are signals we can't algorithmically resolve).
        """
        if ai_confidence < self.soft_review_t:
            return ReviewTier.HARD_REVIEW

        if ai_confidence < self.auto_approve_t:
            return ReviewTier.SOFT_REVIEW

        # Confidence ≥ 0.85
        if has_reasons or citizen_requested_human or is_appeal:
            return ReviewTier.SOFT_REVIEW

        return ReviewTier.AUTO_APPROVE

    # ─── Priority ────────────────────────────────────────────────────────────

    def assign_priority(
        self,
        *,
        tier: ReviewTier,
        ai_confidence: float,
        reasons: list[EscalationReason],
        estimated_annual_benefit_usd: float | None = None,
    ) -> ReviewPriority:
        if tier == ReviewTier.AUTO_APPROVE:
            return ReviewPriority.LOW

        # Always-urgent classes
        if EscalationReason.SENSITIVE_CASE in reasons:
            return ReviewPriority.URGENT
        if ai_confidence < self.urgent_t:
            return ReviewPriority.URGENT

        # High priority classes
        if any(r in reasons for r in (
            EscalationReason.HIGH_VALUE_DECISION,
            EscalationReason.CONTRADICTORY_INFO,
            EscalationReason.DOC_PROFILE_MISMATCH,
        )):
            return ReviewPriority.HIGH
        if ai_confidence < self.high_t:
            return ReviewPriority.HIGH

        # Medium for most soft-review cases
        if tier == ReviewTier.SOFT_REVIEW:
            return ReviewPriority.MEDIUM

        return ReviewPriority.MEDIUM

    # ─── SLA hours ───────────────────────────────────────────────────────────

    @staticmethod
    def estimate_sla_hours(priority: ReviewPriority) -> int:
        return SLA_BY_PRIORITY.get(priority, 24)

    # ─── Review time estimation ──────────────────────────────────────────────

    @staticmethod
    def estimate_review_time(
        *,
        tier: ReviewTier,
        reasons: list[EscalationReason],
        contradiction_count: int,
        doc_count: int,
    ) -> int:
        """
        Minutes a typical reviewer needs.

        Used for queue load balancing — assign cases evenly by expected work-minutes.
        """
        if tier == ReviewTier.AUTO_APPROVE:
            return 0

        base = 5 if tier == ReviewTier.SOFT_REVIEW else 15

        # Each contradiction adds time
        base += 3 * contradiction_count

        # Each doc adds a bit
        base += 1 * min(doc_count, 8)

        # Specific reasons add time
        if EscalationReason.SENSITIVE_CASE in reasons:
            base += 15
        if EscalationReason.HIGH_VALUE_DECISION in reasons:
            base += 5
        if EscalationReason.POLICY_EXCEPTION in reasons:
            base += 10

        return min(base, 90)  # cap at 90 min

    # ─── Required skills ─────────────────────────────────────────────────────

    @staticmethod
    def required_reviewer_skills(
        *,
        program_code: str | None,
        reasons: list[EscalationReason],
        tier: ReviewTier,
    ) -> list[ReviewerSkill]:
        skills: list[ReviewerSkill] = []
        if tier == ReviewTier.HARD_REVIEW:
            skills.append(ReviewerSkill.SENIOR)
        if EscalationReason.SENSITIVE_CASE in reasons:
            skills.append(ReviewerSkill.DV_TRAINED)
            skills.append(ReviewerSkill.SENIOR)

        program_map = {
            "SNAP":      ReviewerSkill.SNAP_SPECIALIST,
            "MEDICAID":  ReviewerSkill.MEDICAID_SPECIALIST,
            "CHIP":      ReviewerSkill.MEDICAID_SPECIALIST,
            "SSI":       ReviewerSkill.SSI_SPECIALIST,
            "SECTION8":  ReviewerSkill.HOUSING_SPECIALIST,
            "VA_HEALTH": ReviewerSkill.VETERAN_SPECIALIST,
        }
        if program_code and program_code.upper() in program_map:
            skills.append(program_map[program_code.upper()])

        # Dedupe while preserving order
        seen: set[ReviewerSkill] = set()
        unique: list[ReviewerSkill] = []
        for s in skills:
            if s not in seen:
                seen.add(s)
                unique.append(s)
        if not unique:
            unique.append(ReviewerSkill.GENERALIST)
        return unique

    # ─── Rationale ───────────────────────────────────────────────────────────

    @staticmethod
    def _build_rationale(
        *,
        tier: ReviewTier,
        priority: ReviewPriority,
        reasons: list[EscalationReason],
        confidence: float,
        sla: int,
    ) -> str:
        if tier == ReviewTier.AUTO_APPROVE:
            return f"AI confidence {confidence:.0%} ≥ 85% with no escalation signals → auto-approve."

        reason_str = ", ".join(r.value for r in reasons) if reasons else "tier-based"
        return (
            f"Tier: {tier.value}. Priority: {priority.value}. SLA: {sla}h. "
            f"AI confidence: {confidence:.0%}. Triggers: {reason_str}."
        )
