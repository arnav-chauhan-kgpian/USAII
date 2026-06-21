"""Confidence schemas."""
from __future__ import annotations

from pydantic import BaseModel, Field


class ConfidenceFactor(BaseModel):
    """One contributor to the overall confidence score."""
    name: str = Field(..., description="profile_completeness | rule_coverage | contradiction_penalty | ...")
    score: float = Field(..., ge=0.0, le=1.0, description="0-1 contribution from this factor")
    weight: float = Field(..., ge=0.0, le=1.0, description="How much this factor contributes to overall")
    weighted_contribution: float = Field(..., description="score × weight")
    explanation: str | None = None
    is_penalty: bool = Field(False, description="If True, this REDUCES the overall score")


class ConfidenceBreakdown(BaseModel):
    """Structured breakdown of how a confidence score was computed."""
    overall: float = Field(..., ge=0.0, le=1.0)
    factors: list[ConfidenceFactor]
    penalties: list[ConfidenceFactor] = Field(default_factory=list)

    # Threshold classification
    tier: str = Field(..., description="high (≥0.85) | medium (0.60-0.85) | low (<0.60)")
    requires_review: bool

    # Plain-language explanation if low
    why_not_higher: str | None = None
