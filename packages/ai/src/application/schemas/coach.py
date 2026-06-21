"""AI Coach schemas."""
from __future__ import annotations

from pydantic import BaseModel, Field


class CoachTip(BaseModel):
    """A short actionable tip from the AI coach."""
    tip_id: str
    category: str = Field(..., description="upload | fix | mistake_warning | approval_tip | timing")
    title: str
    body: str
    priority: int = Field(1, ge=1)
    cta_label: str | None = None
    cta_route: str | None = None
    based_on: list[str] = Field(default_factory=list, description="Signals that triggered this tip")


class CoachAdvice(BaseModel):
    """A complete coaching pass — what to upload, what to fix, common mistakes, approval tips."""
    advice_id: str
    benefit_id: str
    program_code: str

    what_to_upload_next: list[CoachTip] = Field(default_factory=list)
    what_to_fix: list[CoachTip] = Field(default_factory=list)
    common_mistakes_to_avoid: list[CoachTip] = Field(default_factory=list)
    approval_tips: list[CoachTip] = Field(default_factory=list)

    headline: str = Field(..., description="One-line summary of the highest-priority advice")
    encouragement: str | None = Field(
        None,
        description="Brief encouraging message (you're 80% done, etc.)",
    )
