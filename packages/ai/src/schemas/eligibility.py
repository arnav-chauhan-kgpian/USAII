"""Eligibility & prioritization schemas."""
from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class EligibilityDecision(str, Enum):
    ELIGIBLE             = "eligible"
    PARTIALLY_ELIGIBLE   = "partially_eligible"
    INELIGIBLE           = "ineligible"
    INSUFFICIENT_DATA    = "insufficient_data"


class RuleEvaluation(BaseModel):
    """Single rule evaluation result."""
    rule_code: str
    rule_description: str
    citation: str | None = Field(None, description="Regulatory citation e.g. '7 CFR 273.9'")
    passed: bool
    actual_value: str = Field(..., description="The citizen's value (human-readable)")
    threshold: str = Field(..., description="The rule's threshold (human-readable)")
    is_hard_requirement: bool = True
    confidence: float = Field(1.0, ge=0.0, le=1.0)
    weight: float = Field(1.0, ge=0.0)
    reasoning: str | None = Field(None, description="Brief reasoning for this rule's evaluation")


class EligibilityResult(BaseModel):
    """Result of eligibility check for a single benefit program."""
    benefit_id: str
    program_code: str
    program_name: str
    agency: str
    decision: EligibilityDecision
    eligible: bool = Field(..., description="True for ELIGIBLE or PARTIALLY_ELIGIBLE")
    confidence: float = Field(..., ge=0.0, le=1.0)

    # Rule trace
    rules_evaluated: list[RuleEvaluation] = Field(default_factory=list)
    rules_passed_count: int = 0
    rules_failed_count: int = 0
    hard_requirements_met: bool = True

    # Plain reasoning
    one_line_summary: str = Field(..., description="≤140 chars — for chat display")
    detailed_reasoning: str = Field(..., description="Full reasoning, 2-4 sentences")

    # Missing info that could change decision
    blocking_missing_info: list[str] = Field(default_factory=list)
    non_blocking_missing_info: list[str] = Field(default_factory=list)

    # Documents needed if user applies
    required_documents: list[str] = Field(default_factory=list)
    optional_documents: list[str] = Field(default_factory=list)

    # Benefit value
    estimated_monthly_benefit_usd: float | None = Field(None, ge=0)
    estimated_annual_benefit_usd: float | None = Field(None, ge=0)
    benefit_value_explanation: str | None = None

    # Timing
    application_deadline: str | None = Field(None, description="e.g. 'Rolling enrollment' or 'Dec 31, 2024'")
    typical_processing_days: int | None = None

    # Provenance
    rag_chunks_used: list[str] = Field(default_factory=list, description="IDs of pgvector chunks used")
    audit_notes: list[str] = Field(default_factory=list)


class PriorityScore(BaseModel):
    """Multi-criteria scoring of a benefit program."""
    benefit_id: str
    program_code: str

    # Sub-scores (0-1)
    financial_impact_score: float = Field(..., ge=0.0, le=1.0)
    urgency_score:          float = Field(..., ge=0.0, le=1.0)
    ease_of_application:    float = Field(..., ge=0.0, le=1.0)
    citizen_goal_alignment: float = Field(..., ge=0.0, le=1.0)
    approval_likelihood:    float = Field(..., ge=0.0, le=1.0)

    # Weighted aggregate
    composite_score: float = Field(..., ge=0.0, le=1.0)
    rank: int = Field(..., ge=1)

    # Explanation
    why_this_rank: str = Field(..., description="One-sentence justification")
    top_factors: list[str] = Field(default_factory=list, description="The 2-3 factors that drove the rank")


class BenefitProgramRanking(BaseModel):
    """Output of the Prioritization Agent."""
    rankings: list[PriorityScore]
    top_recommendation: PriorityScore | None = None
    overall_strategy: str = Field(..., description="High-level strategy summary for the citizen")
    total_estimated_annual_value_usd: float = Field(0.0, ge=0)
