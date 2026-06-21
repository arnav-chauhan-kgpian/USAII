"""Document schemas — OCR + verification outputs."""
from __future__ import annotations

import uuid
from datetime import date, datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    DRIVERS_LICENSE       = "drivers_license"
    PASSPORT              = "passport"
    STATE_ID              = "state_id"
    TAX_RETURN            = "tax_return"
    PAY_STUB              = "pay_stub"
    BANK_STATEMENT        = "bank_statement"
    SOCIAL_SECURITY_CARD  = "social_security_card"
    BIRTH_CERTIFICATE     = "birth_certificate"
    UTILITY_BILL          = "utility_bill"
    VETERAN_ID            = "veteran_id"
    STUDENT_ID            = "student_id"
    PROOF_OF_RESIDENCE    = "proof_of_residence"
    LEASE_AGREEMENT       = "lease_agreement"
    MORTGAGE_STATEMENT    = "mortgage_statement"
    UNEMPLOYMENT_LETTER   = "unemployment_letter"
    MEDICAL_RECORDS       = "medical_records"
    IMMIGRATION_DOCUMENTS = "immigration_documents"
    UNKNOWN               = "unknown"


class DocumentStatus(str, Enum):
    UPLOADED      = "uploaded"
    PROCESSING    = "processing"
    VERIFIED      = "verified"
    REJECTED      = "rejected"
    NEEDS_REVIEW  = "needs_review"
    EXPIRED       = "expired"
    DUPLICATE     = "duplicate"
    LOW_QUALITY   = "low_quality"


# ─── Field extraction ────────────────────────────────────────────────────────

class FieldExtraction(BaseModel):
    """One extracted field with provenance."""
    field_name: str
    value: Any
    confidence: float = Field(..., ge=0.0, le=1.0)
    bounding_box: list[float] | None = Field(
        None,
        description="[x_min, y_min, x_max, y_max] in normalized 0-1 coords if available",
    )
    raw_text: str | None = Field(None, description="Verbatim OCR text the value was derived from")
    page: int = 1


class ExtractedFields(BaseModel):
    """Structured set of fields extracted from a document. All optional — varies by doc type."""
    # Identity
    full_name: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    middle_name: str | None = None
    date_of_birth: date | None = None
    gender: str | None = None

    # Address
    address_line_1: str | None = None
    address_line_2: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None
    country: str | None = None

    # Document meta
    document_number: str | None = None
    issuing_authority: str | None = None
    issue_date: date | None = None
    expiry_date: date | None = None

    # Financial
    income_gross: float | None = None
    income_net: float | None = None
    income_period: str | None = Field(None, description="weekly|biweekly|monthly|annual")
    employer_name: str | None = None
    account_balance: float | None = None
    account_number_last4: str | None = None
    bank_name: str | None = None

    # Tax-specific
    tax_year: int | None = None
    filing_status: str | None = None
    adjusted_gross_income: float | None = None
    total_income: float | None = None
    dependents_count: int | None = None

    # SSN (masked)
    ssn_last4: str | None = None

    # Veteran-specific
    military_branch: str | None = None
    discharge_type: str | None = None
    service_dates: dict[str, str] | None = None

    # Per-field provenance
    field_metadata: dict[str, FieldExtraction] = Field(default_factory=dict)


class ExtractionResult(BaseModel):
    """Top-level OCR + extraction output for one document."""
    extraction_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    document_id: str

    classification: "DocumentClassification"
    extracted: ExtractedFields
    raw_text: str = Field("", description="Full OCR text")
    detected_language: str = Field("en", description="ISO 639-1")

    # Overall extraction quality
    overall_confidence: float = Field(..., ge=0.0, le=1.0)
    pages_detected: int = 1

    # Failure modes
    has_failures: bool = False
    failure_messages: list[str] = Field(default_factory=list)

    # AI model used
    ocr_model: str = "gpt-4.1"
    extraction_duration_ms: int | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ─── Classification ─────────────────────────────────────────────────────────

class DocumentClassification(BaseModel):
    """The classifier's verdict on what type of document was uploaded."""
    detected_type: DocumentType
    confidence: float = Field(..., ge=0.0, le=1.0)
    alternative_types: list[tuple[DocumentType, float]] = Field(
        default_factory=list,
        description="Other candidate types with their confidence scores",
    )
    rationale: str | None = None
    matches_expected: bool | None = Field(
        None,
        description="True if classification matches what the citizen said they were uploading",
    )


# ─── Verification ────────────────────────────────────────────────────────────

class VerificationFinding(BaseModel):
    """A single quality/validity issue found in a document."""
    severity: str = Field(..., description="info | warning | blocking")
    code: str = Field(..., description="EXPIRED | BLURRY | MISSING_PAGES | TYPE_MISMATCH | LOW_QUALITY | DUPLICATE | OUTSIDE_WINDOW")
    description: str
    affected_field: str | None = None
    suggested_fix: str | None = None


class DocumentVerificationReport(BaseModel):
    """Complete verification report for a document upload."""
    document_id: str
    extraction_id: str
    status: DocumentStatus
    findings: list[VerificationFinding] = Field(default_factory=list)
    quality_score: float = Field(..., ge=0.0, le=1.0)
    is_acceptable: bool
    next_action: str | None = None
    expires_in_days: int | None = None


# ─── Contradictions ─────────────────────────────────────────────────────────

class Contradiction(BaseModel):
    """A discrepancy between document data and citizen-provided profile data."""
    field: str
    citizen_provided: Any
    document_says: Any
    document_id: str
    document_type: DocumentType
    severity: str = Field("warning", description="info | warning | blocking")
    delta_pct: float | None = Field(
        None,
        description="For numeric fields, % difference (0.20 = 20% off)",
    )
    impact_on_eligibility: str = Field(
        "potential",
        description="none | potential | high",
    )
    suggested_resolution: str
    description: str


# ─── Upload metadata ─────────────────────────────────────────────────────────

class DocumentUpload(BaseModel):
    """Metadata for a single document upload, independent of OCR results."""
    document_id: str = Field(default_factory=lambda: f"doc_{uuid.uuid4().hex[:10]}")
    citizen_id: str
    application_id: str | None = None
    expected_document_type: DocumentType | None = Field(
        None,
        description="Which document checklist slot this upload is intended for",
    )
    storage_path: str
    storage_url: str | None = None
    original_filename: str
    file_size_bytes: int
    mime_type: str
    sha256_hex: str = Field(..., description="Content hash — used for duplicate detection")
    page_count: int = 1
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)


# Resolve forward ref
ExtractionResult.model_rebuild()
