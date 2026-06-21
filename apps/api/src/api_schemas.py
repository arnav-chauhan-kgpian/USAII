"""Request/response models for the HTTP API (distinct from engine schemas)."""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8)
    full_name: str = ""


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


class CitizenProfileIn(BaseModel):
    """Loose profile input — all fields optional; forwarded to the engine."""
    model_config = {"extra": "allow"}

    first_name: str | None = None
    last_name: str | None = None
    age: int | None = None
    state_of_residence: str | None = None
    household_size: int | None = None
    number_of_children: int | None = None
    has_children: bool | None = None
    annual_income: float | None = None
    monthly_income: float | None = None
    income_type: str | None = None
    employment_status: str | None = None
    citizenship_status: str | None = None
    is_disabled: bool | None = None
    is_veteran: bool | None = None
    is_student: bool | None = None
    is_pregnant: bool | None = None
    housing_status: str | None = None
    asset_value: float | None = None


class EvaluateRequest(BaseModel):
    profile: CitizenProfileIn
    citizen_id: str | None = None
    program_code: str | None = Field(
        None, description="Evaluate a single program; omit to evaluate all."
    )


class RuleHitOut(BaseModel):
    rule_code: str
    description: str
    citation: str | None = None
    passed: bool
    actual_value: Any = None
    expected: Any = None


class ProgramResultOut(BaseModel):
    benefit_id: str
    program_code: str
    program_name: str | None
    verdict: str
    eligible: bool
    confidence: float
    matched_rules: list[RuleHitOut]
    failed_rules: list[RuleHitOut]
    reasoning: str | None = None
    audit_id: str | None = None
    escalation: dict[str, Any] | None = None
