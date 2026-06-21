"""Timeline schemas."""
from __future__ import annotations

from datetime import datetime, date
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class TimelineStage(str, Enum):
    """Canonical stages of a benefit application lifecycle."""
    ELIGIBILITY_CONFIRMED  = "eligibility_confirmed"
    DOCUMENTS_GATHERING    = "documents_gathering"
    APPLICATION_STARTED    = "application_started"
    READY_TO_SUBMIT        = "ready_to_submit"
    SUBMITTED              = "submitted"
    UNDER_REVIEW           = "under_review"
    ADDITIONAL_INFO_NEEDED = "additional_info_needed"
    APPROVED               = "approved"
    DENIED                 = "denied"
    APPEAL_FILED           = "appeal_filed"
    RENEWAL_DUE            = "renewal_due"
    RENEWAL_COMPLETED      = "renewal_completed"


class StageStatus(str, Enum):
    PENDING    = "pending"
    ACTIVE     = "active"
    COMPLETED  = "completed"
    BLOCKED    = "blocked"
    SKIPPED    = "skipped"


class TimelineEvent(BaseModel):
    """A single event in the application history."""
    event_id: str
    stage: TimelineStage
    title: str
    description: str | None = None
    occurred_at: datetime
    actor: str = Field("system", description="system | ai | citizen | case_worker")
    metadata: dict[str, Any] = Field(default_factory=dict)


class TimelineStep(BaseModel):
    """One step in the rendered timeline (what the UI shows)."""
    stage: TimelineStage
    label: str
    description: str
    status: StageStatus
    completed_at: datetime | None = None
    estimated_completion: str | None = Field(None, description="e.g. '30 days' or 'Jan 15, 2025'")
    icon_hint: str | None = None
    cta_label: str | None = None
    cta_route: str | None = None


class RenewalReminder(BaseModel):
    """A scheduled reminder for re-certification / renewal."""
    reminder_id: str
    benefit_id: str
    program_code: str
    application_id: str | None = None
    renewal_due_date: date
    remind_at: datetime
    days_before: int
    channel: str = Field("in_app", description="in_app | email | sms")
    message: str
    sent: bool = False


class ApplicationTimeline(BaseModel):
    """Full timeline for one application."""
    timeline_id: str
    application_id: str | None = None
    benefit_id: str
    program_code: str

    # Stage progression
    current_stage: TimelineStage
    steps: list[TimelineStep]
    events: list[TimelineEvent] = Field(default_factory=list)

    # Timing
    started_at: datetime
    estimated_submission_at: datetime | None = None
    estimated_decision_at: datetime | None = None
    actual_submission_at: datetime | None = None
    actual_decision_at: datetime | None = None

    # Renewals
    next_renewal_date: date | None = None
    renewal_reminders: list[RenewalReminder] = Field(default_factory=list)

    # Display
    progress_pct: float = Field(0.0, ge=0.0, le=100.0)
    overall_status_label: str
    is_complete: bool = False
