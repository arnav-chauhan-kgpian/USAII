"""Checklist schemas."""
from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class ChecklistItemStatus(str, Enum):
    PENDING       = "pending"
    UPLOADED      = "uploaded"
    PROCESSING    = "processing"
    VERIFIED      = "verified"
    REJECTED      = "rejected"
    NEEDS_REVIEW  = "needs_review"
    EXPIRED       = "expired"


class ChecklistItem(BaseModel):
    """One required document on a checklist."""
    item_id: str
    document_type: str
    label: str
    description: str | None = None
    required: bool = True
    blocking: bool = True
    status: ChecklistItemStatus = ChecklistItemStatus.PENDING

    # Display
    priority: int = Field(1, ge=1, description="1 = highest priority")
    estimated_minutes: int | None = None
    examples: list[str] = Field(default_factory=list)
    alternatives: list[str] = Field(default_factory=list, description="Substitutable document_type codes")

    # Provenance — once uploaded
    document_id: str | None = None
    expires_at: str | None = None
    why_blocking: str | None = None


class NextBestAction(BaseModel):
    """A prioritized concrete next step for the citizen."""
    action_id: str
    title: str
    rationale: str = Field(..., description="WHY this is next — one sentence")
    cta_label: str
    cta_route: str
    priority: int = Field(..., ge=1)
    estimated_minutes: int | None = None
    icon_hint: str | None = None
    blocking: bool = True


class ApplicationChecklist(BaseModel):
    """The full document checklist for one application."""
    checklist_id: str
    application_id: str | None = None
    benefit_id: str
    program_code: str
    program_name: str | None = None

    items: list[ChecklistItem]
    next_actions: list[NextBestAction] = Field(default_factory=list)

    # Progress
    total_items: int = 0
    verified_items: int = 0
    pending_items: int = 0
    blocking_items_remaining: int = 0
    completion_pct: float = Field(0.0, ge=0.0, le=100.0)

    # Timing
    estimated_minutes_remaining: int | None = None
    ready_to_submit: bool = False

    warnings: list[str] = Field(default_factory=list)
