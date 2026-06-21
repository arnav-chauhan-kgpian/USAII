"""Review schemas — case package, decisions, actions, reviewer profiles."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


# ─── Enums ───────────────────────────────────────────────────────────────────

class ReviewTier(str, Enum):
    """Confidence-based routing tier."""
    AUTO_APPROVE  = "auto_approve"     # confidence ≥ 0.85 — no human needed
    SOFT_REVIEW   = "soft_review"      # 0.60 – 0.85 — human spot-checks AI recommendation
    HARD_REVIEW   = "hard_review"      # < 0.60 — human decides from scratch


class ReviewPriority(str, Enum):
    LOW    = "low"
    MEDIUM = "medium"
    HIGH   = "high"
    URGENT = "urgent"


class ReviewStatus(str, Enum):
    PENDING       = "pending"
    ASSIGNED      = "assigned"
    IN_PROGRESS   = "in_progress"
    AWAITING_INFO = "awaiting_info"     # AI requested more info from citizen
    COMPLETED     = "completed"
    CANCELLED     = "cancelled"
    REASSIGNED    = "reassigned"
    ESCALATED     = "escalated"          # escalated to a higher tier reviewer


class EscalationReason(str, Enum):
    LOW_CONFIDENCE          = "low_confidence"
    CONTRADICTORY_INFO      = "contradictory_information"
    MISSING_CRITICAL_DOCS   = "missing_critical_documents"
    BORDERLINE_INCOME       = "borderline_income"
    OCR_UNCERTAINTY         = "ocr_uncertainty"
    CONFLICTING_RULES       = "conflicting_eligibility_rules"
    HIGH_VALUE_DECISION     = "high_value_decision"
    SENSITIVE_CASE          = "sensitive_case"            # DV, immigration, trafficking
    POLICY_EXCEPTION        = "policy_exception"
    CITIZEN_REQUESTED       = "citizen_requested_human"
    DOC_PROFILE_MISMATCH    = "document_profile_mismatch"


class ReviewAction(str, Enum):
    APPROVE          = "approve"
    REJECT           = "reject"
    OVERRIDE_AI      = "override_ai"          # human overrides AI's recommendation
    REQUEST_INFO     = "request_more_information"
    ESCALATE_FURTHER = "escalate_further"
    REASSIGN         = "reassign"
    HOLD             = "hold"                 # temporarily pause


class ReviewerSkill(str, Enum):
    """Skill tags for reviewer routing."""
    GENERALIST          = "generalist"
    SNAP_SPECIALIST     = "snap_specialist"
    MEDICAID_SPECIALIST = "medicaid_specialist"
    SSI_SPECIALIST      = "ssi_specialist"
    HOUSING_SPECIALIST  = "housing_specialist"
    VETERAN_SPECIALIST  = "veteran_specialist"
    IMMIGRATION         = "immigration_cases"
    SENIOR              = "senior"            # for HARD_REVIEW + SENSITIVE
    DV_TRAINED          = "domestic_violence_trained"


# ─── Case package ────────────────────────────────────────────────────────────

class EvidenceItem(BaseModel):
    """One piece of evidence supporting or contradicting eligibility."""
    type: str = Field(..., description="profile_field | document | rule_evaluation | conversation_quote")
    description: str
    value: Any
    source: str
    confidence: float = Field(1.0, ge=0.0, le=1.0)
    supports_eligibility: bool | None = None


class CasePackage(BaseModel):
    """
    Self-contained packet the reviewer reads to decide a case.

    Designed so a busy case worker can decide in < 5 minutes without re-running the AI.
    Contains EVERYTHING the AI saw + EVERYTHING it decided + EVERYTHING that's uncertain.
    """
    # Identity
    citizen_id: str
    benefit_id: str
    program_code: str
    program_name: str | None = None
    decision_id: str = Field(..., description="Links to the EligibilityResponse.decision_id")

    # Headline summary (reviewer reads this first)
    one_paragraph_summary: str = Field(
        ...,
        description="3-5 sentences: who, what, AI's verdict + confidence, where it got stuck, recommendation.",
    )

    # Citizen context (no PII beyond what's necessary)
    citizen_profile_snapshot: dict[str, Any]
    citizen_confidence_score: float = Field(1.0, ge=0.0, le=1.0)

    # Eligibility result
    ai_verdict: str = Field(..., description="EligibilityVerdict value")
    ai_confidence: float = Field(..., ge=0.0, le=1.0)
    ai_eligible: bool

    # Rule trace
    rules_matched: list[dict[str, Any]] = Field(default_factory=list)
    rules_failed: list[dict[str, Any]] = Field(default_factory=list)
    rules_indeterminate: list[dict[str, Any]] = Field(default_factory=list)

    # Reasoning trace (from EligibilityResponse)
    ai_reasoning: str
    confidence_breakdown: dict[str, Any] = Field(default_factory=dict)
    citations: list[dict[str, Any]] = Field(default_factory=list)

    # Documents
    documents: list[dict[str, Any]] = Field(default_factory=list)
    ocr_confidences: dict[str, float] = Field(default_factory=dict)

    # Contradictions / conflicts
    contradictions: list[dict[str, Any]] = Field(default_factory=list)
    blocking_contradictions_count: int = 0

    # AI's recommendation to the reviewer
    ai_recommendation: str = Field(..., description="approve | reject | modify | request_more_info")
    ai_recommendation_rationale: str
    ai_recommendation_confidence: float = Field(..., ge=0.0, le=1.0)
    risk_if_recommendation_followed: str | None = None
    alternative_decisions: list[dict[str, str]] = Field(default_factory=list)

    # Open questions
    unresolved_questions: list[str] = Field(default_factory=list)
    questions_for_citizen: list[str] = Field(default_factory=list)

    # Evidence
    evidence_for_eligibility: list[EvidenceItem] = Field(default_factory=list)
    evidence_against_eligibility: list[EvidenceItem] = Field(default_factory=list)

    # Audit references
    eligibility_audit_record_id: str | None = None
    prior_audit_records: list[str] = Field(default_factory=list)

    # Meta
    built_at: datetime = Field(default_factory=datetime.utcnow)
    builder_version: str = "1.0.0"


# ─── Review case (queue entry) ────────────────────────────────────────────────

class ReviewCase(BaseModel):
    """
    A case in the review queue.

    Wraps a CasePackage with queue metadata: tier, priority, SLA, assignment, status.
    """
    case_id: str = Field(default_factory=lambda: f"case_{uuid.uuid4().hex[:10]}")

    # Routing
    tier: ReviewTier
    priority: ReviewPriority
    reasons: list[EscalationReason]

    # Status
    status: ReviewStatus = ReviewStatus.PENDING

    # Assignment
    assigned_to: str | None = Field(None, description="reviewer user_id")
    assigned_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None

    # SLA
    sla_hours: int = Field(..., ge=1)
    sla_deadline: datetime
    sla_breached: bool = False

    # Case content
    case_package: CasePackage

    # Decision (when completed)
    final_decision: "ReviewDecision | None" = None

    # Required reviewer skills
    required_skills: list[ReviewerSkill] = Field(default_factory=list)
    preferred_reviewer_id: str | None = None

    # Tracking
    reassignment_count: int = 0
    times_escalated: int = 0

    # Meta
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# ─── Review decision ──────────────────────────────────────────────────────────

class ReviewDecision(BaseModel):
    """The reviewer's final decision on a case."""
    decision_id: str = Field(default_factory=lambda: f"rdec_{uuid.uuid4().hex[:10]}")
    case_id: str
    reviewer_id: str
    action: ReviewAction

    # Reasoning (REQUIRED — never accept a decision without explanation)
    reviewer_notes: str = Field(..., min_length=10)
    cited_rules: list[str] = Field(default_factory=list)

    # Did the reviewer agree with the AI?
    agreed_with_ai_recommendation: bool

    # If overriding or modifying — what was changed?
    modified_data: dict[str, Any] | None = None

    # If requesting more info — what?
    info_requested_from_citizen: list[str] = Field(default_factory=list)

    # Time spent (for queue analytics)
    time_spent_seconds: int | None = None

    decided_at: datetime = Field(default_factory=datetime.utcnow)


ReviewCase.model_rebuild()


# ─── Reviewer profile ────────────────────────────────────────────────────────

class ReviewerProfile(BaseModel):
    """A case worker / reviewer's profile and current state for routing."""
    user_id: str
    name: str
    email: str
    skills: list[ReviewerSkill] = Field(default_factory=list)

    # Capacity / availability
    is_available: bool = True
    max_concurrent_cases: int = 5
    current_active_case_count: int = 0
    completed_today_count: int = 0
    completed_this_week_count: int = 0

    # Quality signals
    quality_score: float = Field(0.95, ge=0.0, le=1.0, description="Historical decision quality")
    avg_decision_time_minutes: float = 12.0
    seniority_level: int = Field(1, ge=1, le=5, description="1=junior, 5=senior")

    # Schedule
    time_zone: str = "America/Los_Angeles"
    on_shift: bool = True

    updated_at: datetime = Field(default_factory=datetime.utcnow)
