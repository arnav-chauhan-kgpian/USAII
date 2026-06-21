"""Application Copilot schemas."""
from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field


class DocumentRequirement(BaseModel):
    """A single document the citizen needs to gather."""
    document_type: str
    label: str = Field(..., description="Human-friendly label e.g. 'Pay stub from last 30 days'")
    examples: list[str] = Field(default_factory=list, description="Specific acceptable documents")
    required: bool = True
    status: str = Field("missing", description="missing|uploaded|verified|rejected|expired")
    blocking: bool = Field(True, description="Application cannot be submitted without this")
    why_needed: str | None = None
    expiry_window_days: int | None = Field(None, description="Document must be from last N days")


class ApplicationGap(BaseModel):
    """A piece of missing info or document blocking submission."""
    gap_type: str = Field(..., description="document|profile_field|verification|signature")
    field_or_doc: str
    severity: str = Field("blocking", description="blocking|warning|informational")
    fix_action: str = Field(..., description="What the citizen needs to do")
    estimated_minutes_to_fix: int | None = None


class NextAction(BaseModel):
    """A concrete next step for the citizen."""
    action_id: str
    title: str = Field(..., description="Short imperative title")
    description: str
    cta_label: str = Field(..., description="Button text")
    cta_route: str = Field(..., description="Frontend route to navigate to")
    priority: int = Field(..., ge=1, description="1 = highest priority")
    estimated_minutes: int | None = None
    icon_hint: str | None = Field(None, description="Lucide icon name for UI")


class FormSection(BaseModel):
    """A section of the auto-filled application form."""
    section_id: str
    section_title: str
    fields: dict[str, str] = Field(default_factory=dict, description="field_name → autofilled value")
    field_confidence: dict[str, float] = Field(default_factory=dict)
    needs_review: bool = False
    review_reason: str | None = None


class ApplicationChecklist(BaseModel):
    """Output of the Application Copilot Agent."""
    application_id: str | None = None
    benefit_id: str
    program_code: str
    program_name: str

    # Progress
    status: str = Field("incomplete", description="incomplete|ready_to_submit|submitted")
    completion_pct: float = Field(..., ge=0.0, le=100.0)
    blocking_gap_count: int = 0
    warning_gap_count: int = 0

    # Document checklist
    document_requirements: list[DocumentRequirement] = Field(default_factory=list)

    # Auto-filled form
    form_sections: list[FormSection] = Field(default_factory=list)

    # Gaps & warnings
    gaps: list[ApplicationGap] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    # Next actions for the citizen
    next_actions: list[NextAction] = Field(default_factory=list)

    # Submission guidance
    ready_to_submit: bool = False
    submission_steps: list[str] = Field(default_factory=list)
    estimated_processing_days: int | None = None


class ApplicationDraft(BaseModel):
    """Auto-filled application draft."""
    benefit_id: str
    form_fields: dict[str, str] = Field(default_factory=dict)
    field_confidence: dict[str, float] = Field(default_factory=dict)
    field_sources: dict[str, str] = Field(
        default_factory=dict,
        description="field_name → 'citizen_profile' | 'document:doc_id' | 'inferred'",
    )
    autofill_completeness_pct: float = Field(0.0, ge=0.0, le=100.0)
