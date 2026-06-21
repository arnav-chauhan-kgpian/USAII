"""
Entity Pydantic models for the Benefits Knowledge Graph.

Four node types:
    Benefit, EligibilityRule, DocumentRequirement, ApplicationProcess

Five edge types:
    ELIGIBLE_FOR, HAS_RULE, REQUIRES, HAS_APPLICATION, RELATED_TO
"""
from __future__ import annotations

import uuid
from datetime import date
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field, field_validator


# ─── Enums ───────────────────────────────────────────────────────────────────

class BenefitType(str, Enum):
    FOOD                = "food"
    HEALTHCARE          = "healthcare"
    CASH_ASSISTANCE     = "cash_assistance"
    HOUSING             = "housing"
    ENERGY              = "energy"
    CHILD_CARE          = "child_care"
    EDUCATION           = "education"
    UNEMPLOYMENT        = "unemployment"
    DISABILITY          = "disability"
    VETERAN             = "veteran"
    TAX_CREDIT          = "tax_credit"
    NUTRITION           = "nutrition"
    EMPLOYMENT_SUPPORT  = "employment_support"


class RenewalFrequency(str, Enum):
    MONTHLY     = "monthly"
    QUARTERLY   = "quarterly"
    BIANNUAL    = "biannual"
    ANNUAL      = "annual"
    BIENNIAL    = "biennial"
    ONCE        = "once"
    CONTINUOUS  = "continuous"


class RuleType(str, Enum):
    INCOME       = "income"
    AGE          = "age"
    CITIZENSHIP  = "citizenship"
    RESIDENCY    = "residency"
    HOUSEHOLD    = "household"
    DISABILITY   = "disability"
    CATEGORICAL  = "categorical"
    EMPLOYMENT   = "employment"
    STUDENT      = "student"
    VETERAN      = "veteran"
    ASSET        = "asset"
    PROCEDURAL   = "procedural"


class VerificationType(str, Enum):
    DOCUMENT_UPLOAD   = "document_upload"
    SELF_ATTESTATION  = "self_attestation"
    GOVERNMENT_VERIFY = "government_verify"
    THIRD_PARTY       = "third_party"
    INTERVIEW         = "interview"


class EdgeType(str, Enum):
    ELIGIBLE_FOR     = "ELIGIBLE_FOR"     # Citizen → Benefit
    HAS_RULE         = "HAS_RULE"         # Benefit → EligibilityRule
    REQUIRES         = "REQUIRES"         # Benefit → DocumentRequirement
    HAS_APPLICATION  = "HAS_APPLICATION"  # Benefit → ApplicationProcess
    RELATED_TO       = "RELATED_TO"       # Benefit ↔ Benefit
    SUBSTITUTES      = "SUBSTITUTES"      # Document ↔ Document (alternative)
    REQUIRES_RULE    = "REQUIRES_RULE"    # EligibilityRule → EligibilityRule (chained)


# ─── Eligibility rule ────────────────────────────────────────────────────────

class IncomeThreshold(BaseModel):
    """Income limit, possibly household-size adjusted and FPL-based."""
    unit: str = Field(..., description="pct_fpl | usd_annual | usd_monthly | pct_smi")
    value: float
    household_size_adjusted: bool = True
    gross_or_net: str = Field("gross", description="gross | net")
    state_overrides: dict[str, float] = Field(default_factory=dict)


class EligibilityRule(BaseModel):
    """A single eligibility rule attached to a Benefit."""
    id: str = Field(default_factory=lambda: f"rule_{uuid.uuid4().hex[:8]}")
    benefit_id: str
    rule_code: str = Field(..., description="e.g. SNAP_GROSS_INCOME")
    rule_type: RuleType
    description: str = Field(..., description="Human-readable")

    # Field-spec form (simple rules)
    income_limit:           IncomeThreshold | None = None
    age_requirement:        dict[str, Any] | None = Field(None, description="e.g. {'min': 18} or {'max': 64}")
    student_requirement:    dict[str, Any] | None = None
    employment_requirement: dict[str, Any] | None = None
    citizenship_requirement: list[str] | None = Field(None, description="Allowed citizenship statuses")
    household_size:         dict[str, int] | None = Field(None, description="{'min': 1, 'max': 8}")
    disability_requirement: bool | None = None
    veteran_requirement:    bool | None = None
    special_conditions:     list[str] = Field(default_factory=list)

    # Generic operator form (complex rules)
    operator:        str | None = Field(None, description="lte | gte | eq | in | between | and | or")
    threshold_value: float | None = None
    threshold_unit:  str | None = None
    rule_logic:      dict[str, Any] = Field(default_factory=dict)

    # Meta
    is_hard_requirement: bool = True
    weight: float = Field(1.0, ge=0.0)
    regulatory_citation: str | None = None
    effective_date: date | None = None
    expiry_date: date | None = None
    is_active: bool = True

    # For embedding
    searchable_text: str | None = Field(None, description="Concatenated text for embedding generation")


# ─── Document requirement ────────────────────────────────────────────────────

class DocumentRequirement(BaseModel):
    """A document needed to apply for a Benefit."""
    id: str = Field(default_factory=lambda: f"doc_{uuid.uuid4().hex[:8]}")
    benefit_id: str
    name: str = Field(..., description="e.g. 'Proof of Income'")
    document_type: str = Field(..., description="Machine code e.g. 'proof_of_income'")
    description: str | None = None
    required: bool = True
    alternatives: list[str] = Field(default_factory=list, description="List of document_type codes that substitute")
    verification_type: VerificationType = VerificationType.DOCUMENT_UPLOAD
    expiry_window_days: int | None = None
    example_documents: list[str] = Field(default_factory=list)


# ─── Application process ────────────────────────────────────────────────────

class ApplicationStep(BaseModel):
    order: int
    title: str
    description: str
    estimated_minutes: int | None = None


class ApplicationProcess(BaseModel):
    id: str = Field(default_factory=lambda: f"app_{uuid.uuid4().hex[:8]}")
    benefit_id: str
    steps: list[ApplicationStep] = Field(default_factory=list)
    deadlines: list[str] = Field(default_factory=list)
    estimated_total_minutes: int | None = None
    online_available: bool = False
    online_url: str | None = None
    phone_available: bool = False
    phone_number: str | None = None
    in_person_available: bool = False
    office_locator_url: str | None = None
    office_locations: list[str] = Field(default_factory=list)
    typical_processing_days: int | None = None
    expedited_processing_available: bool = False
    expedited_criteria: list[str] = Field(default_factory=list)


# ─── Benefit (the central entity) ────────────────────────────────────────────

class BenefitAmount(BaseModel):
    """Structured benefit value — supports fixed, formula-based, and ranged values."""
    type: str = Field(..., description="fixed | formula | range | varies")
    value: float | None = None
    min_value: float | None = None
    max_value: float | None = None
    unit: str = Field("usd_monthly", description="usd_monthly | usd_annual | usd_one_time | free_service")
    formula_explanation: str | None = None
    state_overrides: dict[str, dict] = Field(default_factory=dict)


class Benefit(BaseModel):
    """Central Benefit node — the hub of the knowledge graph."""
    id: str = Field(default_factory=lambda: f"benefit_{uuid.uuid4().hex[:8]}")
    program_code: str = Field(..., description="e.g. SNAP, SSI, MEDICAID")
    name: str
    short_name: str | None = None
    description: str
    eligibility_summary: str

    # Organization
    agency: str = Field(..., description="e.g. USDA, HHS, SSA")
    federal_or_state: str = Field(..., description="federal | state | local")
    state: str | None = Field(None, description="ISO state code, null for federal")
    program_type: BenefitType

    # Value
    benefit_amount: BenefitAmount
    renewal_frequency: RenewalFrequency = RenewalFrequency.ANNUAL

    # URLs
    official_url: str | None = None
    info_url: str | None = None

    # Discovery
    tags: list[str] = Field(default_factory=list, description="Keywords for search")
    alternative_names: list[str] = Field(default_factory=list, description="e.g. 'Food Stamps' for SNAP")

    # Computed/cached
    is_active: bool = True
    last_verified_at: date | None = None

    @field_validator("state")
    @classmethod
    def upper_state(cls, v: str | None) -> str | None:
        return v.upper() if v else v


# ─── Edges ───────────────────────────────────────────────────────────────────

class RelationshipEdge(BaseModel):
    """A typed edge in the knowledge graph."""
    from_id: str
    to_id: str
    edge_type: EdgeType
    weight: float = Field(1.0, ge=0.0, le=1.0, description="Relationship strength")
    properties: dict[str, Any] = Field(default_factory=dict)
