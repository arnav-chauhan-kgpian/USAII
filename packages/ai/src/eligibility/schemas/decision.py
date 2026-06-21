"""Eligibility decision schemas — the engine's output."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
import uuid


class EligibilityVerdict(str, Enum):
    ELIGIBLE             = "eligible"
    PARTIALLY_ELIGIBLE   = "partially_eligible"
    INELIGIBLE           = "ineligible"
    INSUFFICIENT_DATA    = "insufficient_data"
    REQUIRES_HUMAN       = "requires_human"


class RuleHit(BaseModel):
    """One rule's evaluation result."""
    rule_code: str
    description: str
    citation: str | None = None
    passed: bool
    actual_value: Any
    expected: Any = Field(..., description="Threshold or required value, human-readable")
    operator: str
    is_hard_requirement: bool = True
    weight: float = 1.0
    reasoning: str | None = None

    # Provenance — which profile field(s) drove this result
    fields_used: list[str] = Field(default_factory=list)

    # For deferred / context-dependent evaluation
    used_default_value: bool = False
    used_assumption: bool = False


class MissingField(BaseModel):
    """A piece of missing info that could change the decision."""
    field: str
    why_needed: str
    blocking: bool = Field(..., description="True if eligibility cannot be determined without it")
    rules_affected: list[str] = Field(default_factory=list)
    suggested_question: str | None = None


class Assumption(BaseModel):
    """A defaulted or inferred value the engine used because data was missing."""
    field: str
    assumed_value: Any
    reason: str = Field(..., description="Why this assumption was reasonable")
    affects_rules: list[str] = Field(default_factory=list)
    confidence_impact: float = Field(..., ge=0.0, le=1.0, description="How much this lowered confidence")


class Citation(BaseModel):
    """A regulatory citation backing a rule decision."""
    rule_code: str
    citation: str
    authority: str = Field("federal_regulation", description="federal_regulation|state_statute|policy_memo|...")
    url: str | None = None


class EligibilityResponse(BaseModel):
    """
    Top-level engine output — the structured eligibility decision.

    Designed to drop directly into the UI components (ExplainabilityPanel,
    EligibilityResultCard) and into the audit_logs table for replay.
    """
    decision_id: str = Field(default_factory=lambda: str(uuid.uuid4()))

    # Primary verdict
    eligible: bool
    verdict: EligibilityVerdict
    benefit_id: str
    program_code: str
    program_name: str | None = None

    # Confidence
    confidence: float = Field(..., ge=0.0, le=1.0)
    escalation_required: bool

    # Rule trace
    matched_rules: list[RuleHit] = Field(default_factory=list)
    failed_rules:  list[RuleHit] = Field(default_factory=list)
    rules_total:   int = 0

    # Gaps
    missing_information: list[MissingField] = Field(default_factory=list)
    assumptions: list[Assumption] = Field(default_factory=list)

    # Human-readable
    one_line_summary: str = Field(..., description="≤140 chars for chat display")
    reasoning: str = Field(..., description="Full human-readable explanation, 2-4 sentences")
    why_eligible: list[str] = Field(default_factory=list)
    why_not_eligible: list[str] = Field(default_factory=list)
    suggested_next_steps: list[str] = Field(default_factory=list)

    # Provenance
    citations: list[Citation] = Field(default_factory=list)

    # Confidence breakdown (filled by ConfidenceScorer)
    confidence_breakdown: dict[str, Any] = Field(default_factory=dict)

    # Meta
    engine_version: str = "1.0.0"
    ai_model: str | None = None
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)
    duration_ms: int | None = None

    # Audit reference (set after writing audit record)
    audit_record_id: str | None = None
