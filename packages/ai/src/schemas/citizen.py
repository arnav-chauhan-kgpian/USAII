"""Citizen profile schemas — outputs of the Intake Agent."""
from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator, field_validator


class IncomeType(str, Enum):
    EMPLOYED      = "employed"
    SELF_EMPLOYED = "self_employed"
    UNEMPLOYED    = "unemployed"
    DISABILITY    = "disability"
    RETIRED       = "retired"
    STUDENT       = "student"
    NONE          = "none"
    MIXED         = "mixed"


class CitizenshipStatus(str, Enum):
    US_CITIZEN         = "us_citizen"
    PERMANENT_RESIDENT = "permanent_resident"
    REFUGEE            = "refugee"
    ASYLEE             = "asylee"
    DACA               = "daca"
    UNDOCUMENTED       = "undocumented"
    OTHER              = "other"
    UNKNOWN            = "unknown"


class HousingStatus(str, Enum):
    OWNED     = "owned"
    RENTED    = "rented"
    HOMELESS  = "homeless"
    SHELTER   = "shelter"
    TEMPORARY = "temporary"
    OTHER     = "other"


class MaritalStatus(str, Enum):
    SINGLE                = "single"
    MARRIED               = "married"
    DIVORCED              = "divorced"
    WIDOWED               = "widowed"
    SEPARATED             = "separated"
    DOMESTIC_PARTNERSHIP  = "domestic_partnership"


class ProfileGap(BaseModel):
    """A specific piece of missing information."""
    field: str = Field(..., description="Profile field name (e.g. 'annual_income')")
    importance: float = Field(..., ge=0.0, le=1.0, description="0=optional, 1=blocking")
    suggested_question: str = Field(..., description="Conversational question to ask citizen")
    affects_programs: list[str] = Field(default_factory=list, description="Program codes that need this field")


class CitizenProfile(BaseModel):
    """
    Complete structured citizen profile.

    All fields nullable — built incrementally across conversation turns.
    Each turn produces a CitizenProfileDelta that gets merged in.
    """
    # Identity
    first_name: str | None = None
    last_name: str | None = None
    age: int | None = Field(None, ge=0, le=120)
    date_of_birth: date | None = None
    gender: str | None = None

    # Geography
    state_of_residence: str | None = Field(None, min_length=2, max_length=2, description="ISO state code")
    zip_code: str | None = None
    county: str | None = None

    # Household
    household_size: int | None = Field(None, ge=1, le=20)
    marital_status: MaritalStatus | None = None
    number_of_children: int | None = Field(None, ge=0, le=20)
    number_of_dependents: int | None = Field(None, ge=0, le=20)
    has_children: bool | None = None
    is_pregnant: bool | None = None

    # Financial
    annual_income: float | None = Field(None, ge=0)
    monthly_income: float | None = Field(None, ge=0)
    income_type: IncomeType | None = None
    has_assets: bool | None = None
    asset_value: float | None = Field(None, ge=0)
    monthly_expenses: float | None = Field(None, ge=0)

    # Status flags
    employment_status: str | None = None
    is_student: bool | None = None
    is_veteran: bool | None = None
    military_service: str | None = None
    is_disabled: bool | None = None
    disability_type: str | None = None

    # Citizenship & residency
    citizenship_status: CitizenshipStatus | None = None
    years_in_us: int | None = None

    # Housing
    housing_status: HousingStatus | None = None
    is_homeless: bool | None = None
    months_at_current_address: int | None = None

    # Meta
    profile_completeness_pct: float = Field(0.0, ge=0.0, le=100.0)
    confidence_score: float = Field(1.0, ge=0.0, le=1.0, description="Confidence in profile correctness")
    detected_contradictions: list[str] = Field(default_factory=list)
    gaps: list[ProfileGap] = Field(default_factory=list)
    raw_user_quotes: dict[str, str] = Field(
        default_factory=dict,
        description="Original verbatim quotes citizens used — for audit trail",
    )

    @model_validator(mode="after")
    def validate_consistency(self) -> "CitizenProfile":
        """Detect simple internal contradictions."""
        contradictions: list[str] = []
        if self.has_children is True and self.number_of_children == 0:
            contradictions.append("has_children=True but number_of_children=0")
        if self.is_pregnant and self.gender == "male":
            contradictions.append("is_pregnant=True with gender=male")
        if self.age is not None and self.age < 18 and self.is_student is False and self.income_type == IncomeType.EMPLOYED:
            contradictions.append("Minor reported as employed but not student — verify")
        if self.annual_income is not None and self.monthly_income is not None:
            if abs(self.annual_income - self.monthly_income * 12) > self.annual_income * 0.15:
                contradictions.append(
                    f"annual_income (${self.annual_income:.0f}) ≠ 12 × monthly_income (${self.monthly_income * 12:.0f})"
                )
        self.detected_contradictions = list({*self.detected_contradictions, *contradictions})
        return self

    def merge(self, delta: "CitizenProfileDelta") -> "CitizenProfile":
        """Merge a delta into this profile, returning a new profile."""
        update = self.model_dump()
        for k, v in delta.model_dump(exclude_unset=True).items():
            if k in ("raw_user_quotes",):
                update[k] = {**update.get(k, {}), **(v or {})}
            elif v is not None:
                update[k] = v
        return CitizenProfile(**update)


class CitizenProfileDelta(BaseModel):
    """
    A partial profile update from a single conversation turn.

    Only includes fields the agent extracted from the latest user message.
    All fields explicitly nullable; unset fields are not merged.
    """
    first_name: str | None = None
    last_name: str | None = None
    age: int | None = Field(None, ge=0, le=120)
    state_of_residence: str | None = Field(None, min_length=2, max_length=2)
    zip_code: str | None = None
    household_size: int | None = Field(None, ge=1, le=20)
    marital_status: MaritalStatus | None = None
    number_of_children: int | None = Field(None, ge=0, le=20)
    is_pregnant: bool | None = None
    annual_income: float | None = Field(None, ge=0)
    monthly_income: float | None = Field(None, ge=0)
    income_type: IncomeType | None = None
    employment_status: str | None = None
    is_student: bool | None = None
    is_veteran: bool | None = None
    military_service: str | None = None
    is_disabled: bool | None = None
    disability_type: str | None = None
    citizenship_status: CitizenshipStatus | None = None
    housing_status: HousingStatus | None = None
    raw_user_quotes: dict[str, str] = Field(default_factory=dict)
    extraction_confidence: float = Field(1.0, ge=0.0, le=1.0)

    @field_validator("state_of_residence")
    @classmethod
    def uppercase_state(cls, v: str | None) -> str | None:
        return v.upper() if v else v
