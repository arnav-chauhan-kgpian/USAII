"""Review audit schemas — immutable record of every action."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class ReviewAuditEventType(str, Enum):
    CASE_CREATED        = "case.created"
    CASE_ASSIGNED       = "case.assigned"
    CASE_REASSIGNED     = "case.reassigned"
    CASE_STARTED        = "case.started"
    CASE_HELD           = "case.held"
    CASE_RESUMED        = "case.resumed"

    DECISION_APPROVED   = "decision.approved"
    DECISION_REJECTED   = "decision.rejected"
    DECISION_OVERRIDE   = "decision.override_ai"
    INFO_REQUESTED      = "decision.info_requested"
    CASE_ESCALATED      = "decision.escalated"

    SLA_BREACHED        = "sla.breached"
    SLA_WARNING         = "sla.warning"

    REVIEWER_ASSIGNED   = "reviewer.assigned"
    REVIEWER_UNAVAILABLE = "reviewer.unavailable"

    NOTIFICATION_SENT   = "notification.sent"
    NOTIFICATION_FAILED = "notification.failed"

    AI_RECOMMENDATION_AGREED   = "ai_recommendation.agreed"
    AI_RECOMMENDATION_OVERRIDDEN = "ai_recommendation.overridden"


class ReviewAuditEvent(BaseModel):
    """
    A single immutable audit event in the review system.

    Append-only — never updated or deleted. Checksum-protected.
    Every reviewer action, every state transition, every notification is recorded.
    """
    audit_id: str = Field(default_factory=lambda: f"audit_{uuid.uuid4().hex[:12]}")
    event_type: ReviewAuditEventType

    # Subject
    case_id: str
    citizen_id: str | None = None

    # Actor (who did the thing)
    actor_id: str = Field(..., description="reviewer user_id, 'system', or 'ai_agent'")
    actor_role: str = Field("system", description="reviewer | supervisor | citizen | system | ai_agent")

    # Action context
    action: str | None = None
    reason: str | None = None

    # Before / after state (for mutations)
    before_state: dict[str, Any] | None = None
    after_state: dict[str, Any] | None = None

    # Confidence at time of action
    ai_confidence_at_action: float | None = Field(None, ge=0.0, le=1.0)

    # Free-form payload
    payload: dict[str, Any] = Field(default_factory=dict)

    # Provenance
    request_id: str | None = None
    correlation_id: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None

    # Versioning (for replay)
    engine_version: str = "1.0.0"
    review_version: str = "1.0.0"

    # Sensitivity
    is_sensitive: bool = False

    # Immutability
    created_at: datetime = Field(default_factory=datetime.utcnow)
    checksum: str | None = Field(None, description="SHA-256 over canonical content")


# ─── Diff result ─────────────────────────────────────────────────────────────

class AuditDiffResult(BaseModel):
    """Diff between two audit events on the same case."""
    earlier_audit_id: str
    later_audit_id: str
    case_id: str
    status_changed: bool
    assignee_changed: bool
    confidence_delta: float | None = None
    fields_changed: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    elapsed_seconds: int
