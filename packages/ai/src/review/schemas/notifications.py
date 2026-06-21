"""Notification schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class NotificationKind(str, Enum):
    # To reviewer / case worker
    REVIEW_REQUIRED      = "review_required"
    REVIEW_REASSIGNED    = "review_reassigned"
    SLA_WARNING          = "sla_warning"
    SLA_BREACHED         = "sla_breached"

    # To citizen
    MORE_DOCS_NEEDED     = "more_documents_needed"
    CASE_APPROVED        = "case_approved"
    CASE_REJECTED        = "case_rejected"
    CASE_UNDER_REVIEW    = "case_under_review"
    INFO_REQUESTED       = "info_requested_from_citizen"
    CASE_ESCALATED       = "case_escalated"

    # To supervisor
    HIGH_VALUE_DECISION  = "high_value_decision_alert"
    UNUSUAL_PATTERN      = "unusual_pattern_alert"


class NotificationChannel(str, Enum):
    IN_APP    = "in_app"
    EMAIL     = "email"
    SMS       = "sms"
    PUSH      = "push"
    SLACK     = "slack"
    WEBSOCKET = "websocket"


class NotificationPriority(str, Enum):
    LOW    = "low"
    NORMAL = "normal"
    HIGH   = "high"
    URGENT = "urgent"


class Notification(BaseModel):
    """A queued notification ready to be dispatched."""
    notification_id: str = Field(default_factory=lambda: f"notif_{uuid.uuid4().hex[:10]}")
    kind: NotificationKind
    channel: NotificationChannel
    priority: NotificationPriority = NotificationPriority.NORMAL

    # Recipient
    recipient_id: str = Field(..., description="user_id (reviewer) or citizen_id")
    recipient_role: str = Field("reviewer", description="reviewer | citizen | supervisor")

    # Content
    subject: str
    body: str
    cta_label: str | None = None
    cta_url: str | None = None

    # Context
    case_id: str | None = None
    citizen_id: str | None = None

    # Lifecycle
    scheduled_for: datetime | None = Field(None, description="None = send immediately")
    sent_at: datetime | None = None
    delivered: bool = False
    failed_reason: str | None = None
    retry_count: int = 0

    # Free-form data
    metadata: dict[str, Any] = Field(default_factory=dict)

    created_at: datetime = Field(default_factory=datetime.utcnow)
