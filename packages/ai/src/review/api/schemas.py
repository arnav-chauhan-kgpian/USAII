"""API request/response schemas for the review dashboard."""
from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field
from typing import Any

from ..schemas.review import ReviewTier, ReviewPriority, ReviewStatus, ReviewAction
from ..review_queue.sla_tracker import SLAStatus


# ─── Requests ────────────────────────────────────────────────────────────────

class ApproveRequest(BaseModel):
    reviewer_notes: str = Field(..., min_length=10)
    agreed_with_ai_recommendation: bool = True
    cited_rules: list[str] = Field(default_factory=list)
    modified_data: dict[str, Any] | None = None
    time_spent_seconds: int | None = None


class RejectRequest(BaseModel):
    reviewer_notes: str = Field(..., min_length=10)
    agreed_with_ai_recommendation: bool = True
    cited_rules: list[str] = Field(default_factory=list)
    time_spent_seconds: int | None = None


class RequestInfoRequest(BaseModel):
    reviewer_notes: str = Field(..., min_length=10)
    info_requested_from_citizen: list[str] = Field(..., min_length=1)
    agreed_with_ai_recommendation: bool = True
    time_spent_seconds: int | None = None


class ReassignRequest(BaseModel):
    new_reviewer_id: str
    reason: str = Field(..., min_length=5)


class EscalateRequest(BaseModel):
    reason: str = Field(..., min_length=10)


# ─── Responses ───────────────────────────────────────────────────────────────

class CaseListItem(BaseModel):
    """Compact card-style item for queue lists."""
    case_id: str
    citizen_id: str
    program_code: str
    program_name: str | None = None
    tier: ReviewTier
    priority: ReviewPriority
    status: ReviewStatus
    ai_confidence: float
    ai_verdict: str
    assigned_to: str | None = None
    sla_deadline: datetime
    hours_remaining: float
    sla_status: SLAStatus
    one_line_summary: str
    created_at: datetime
    is_high_value: bool = False
    has_contradictions: bool = False
    reasons: list[str] = Field(default_factory=list)


class CaseListResponse(BaseModel):
    items: list[CaseListItem]
    total: int
    pending_count: int = 0
    urgent_count: int = 0
    sla_breached_count: int = 0
    sla_critical_count: int = 0


class CaseDetail(BaseModel):
    """Full case payload — includes the CasePackage + audit timeline."""
    case_id: str
    tier: ReviewTier
    priority: ReviewPriority
    status: ReviewStatus
    assigned_to: str | None
    sla_deadline: datetime
    hours_remaining: float
    sla_status: SLAStatus
    reasons: list[str]
    case_package: dict[str, Any]
    audit_timeline: list[dict[str, Any]] = Field(default_factory=list)


class DecisionResponse(BaseModel):
    """Response after a reviewer takes action."""
    case_id: str
    decision_id: str
    action: ReviewAction
    status: ReviewStatus
    audit_id: str | None = None
    notification_count: int = 0
    message: str
