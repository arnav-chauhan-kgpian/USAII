"""Human escalation schemas."""
from __future__ import annotations

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class EscalationReason(str, Enum):
    LOW_CONFIDENCE          = "low_confidence"
    CONFLICTING_INFORMATION = "conflicting_information"
    AMBIGUOUS_ELIGIBILITY   = "ambiguous_eligibility"
    INCOMPLETE_PROFILE      = "incomplete_profile"
    DOCUMENT_MISMATCH       = "document_mismatch"
    POLICY_EXCEPTION        = "policy_exception"
    HIGH_VALUE_DECISION     = "high_value_decision"
    SENSITIVE_CASE          = "sensitive_case"
    USER_REQUESTED          = "user_requested"


class ReviewPriority(str, Enum):
    LOW    = "low"
    MEDIUM = "medium"
    HIGH   = "high"
    URGENT = "urgent"


class SuggestedDecision(BaseModel):
    """The AI's best guess at what the human reviewer should decide."""
    recommendation: str = Field(..., description="approve|reject|modify|request_more_info")
    confidence: float = Field(..., ge=0.0, le=1.0)
    rationale: str = Field(..., description="Why the AI recommends this")
    risk_if_wrong: str = Field(..., description="What could go wrong if this recommendation is followed")
    alternative_decisions: list[dict[str, str]] = Field(default_factory=list)


class EvidenceItem(BaseModel):
    """A single piece of evidence in the review package."""
    type: str = Field(..., description="profile_field|document|conversation_quote|rule_evaluation")
    description: str
    value: Any
    source: str
    confidence: float = Field(1.0, ge=0.0, le=1.0)
    supports_eligibility: bool | None = None


class EscalationPackage(BaseModel):
    """
    Complete handoff package for human case worker review.

    Designed so the reviewer can make a decision in < 5 minutes without
    re-doing any of the AI's work — full audit trail attached.
    """
    escalation_id: str | None = None
    citizen_id: str
    benefit_id: str
    program_code: str
    program_name: str

    # Classification
    reasons: list[EscalationReason]
    priority: ReviewPriority
    sla_hours: int

    # Snapshot of AI state at escalation
    ai_confidence: float = Field(..., ge=0.0, le=1.0)
    eligibility_decision: str = Field(..., description="The decision the AI reached or got stuck on")
    citizen_profile_snapshot: dict[str, Any]
    ai_reasoning_trace: list[dict[str, Any]] = Field(default_factory=list)

    # Evidence the reviewer needs
    evidence_for_eligibility: list[EvidenceItem] = Field(default_factory=list)
    evidence_against_eligibility: list[EvidenceItem] = Field(default_factory=list)
    conflicting_data_points: list[str] = Field(default_factory=list)

    # AI's recommendation (reviewer can override)
    suggested_decision: SuggestedDecision

    # What the AI couldn't resolve
    unresolved_questions: list[str] = Field(default_factory=list)
    questions_for_citizen: list[str] = Field(
        default_factory=list,
        description="Questions the reviewer should ask the citizen if they get in touch",
    )

    # Audit
    escalated_at_iso: str
    triggering_message_id: str | None = None
    conversation_id: str | None = None

    # Human-friendly summary
    one_paragraph_summary: str = Field(
        ...,
        description="The reviewer reads this first. 3-5 sentences explaining the case and the AI's hangup.",
    )
