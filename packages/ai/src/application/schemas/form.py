"""Form-fill schemas."""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class FormField(BaseModel):
    """One field on a benefit application form."""
    field_id: str
    label: str
    field_type: str = Field(..., description="text|number|date|select|radio|checkbox|email|phone|currency|ssn|signature")
    required: bool = True

    # Source mapping — where to pull the value from
    source_field: str | None = Field(
        None,
        description="Dotted path on citizen profile, e.g. 'annual_income' or 'address.city'. "
                    "None means the field has no auto-fill source.",
    )
    source_document_field: str | None = Field(
        None,
        description="Dotted path on a document's ExtractedFields, e.g. 'extracted.adjusted_gross_income'",
    )
    options: list[str] | None = None
    validation_pattern: str | None = None
    sensitive: bool = Field(
        False,
        description="If True, must never be auto-filled (SSN, signature, PIN, password, etc.)",
    )

    # Filled values
    value: Any = None
    confidence: float | None = Field(None, ge=0.0, le=1.0)
    source: str | None = Field(
        None,
        description="profile | document:doc_id | inferred | citizen_provided | blank",
    )
    needs_review: bool = False
    review_reason: str | None = None


class FormSection(BaseModel):
    """A logical section of the application form."""
    section_id: str
    section_title: str
    description: str | None = None
    fields: list[FormField]
    completed: bool = False
    completion_pct: float = Field(0.0, ge=0.0, le=100.0)


class FilledForm(BaseModel):
    """An autofilled application form, ready for citizen review."""
    form_id: str
    benefit_id: str
    program_code: str
    sections: list[FormSection]

    # Aggregates
    total_fields: int
    filled_fields: int
    sensitive_fields_left_blank: int
    fields_needing_review: int
    overall_completion_pct: float = Field(0.0, ge=0.0, le=100.0)
    overall_confidence: float = Field(0.0, ge=0.0, le=1.0)

    ready_for_review: bool = False


class AutofillReport(BaseModel):
    """Report on what was auto-filled, what was skipped, and why."""
    form_id: str
    autofilled_count: int = 0
    blanked_sensitive_count: int = 0
    skipped_no_source_count: int = 0
    skipped_low_confidence_count: int = 0
    skipped_field_ids: list[str] = Field(default_factory=list)
    sensitive_skipped_field_ids: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    audit_notes: list[str] = Field(default_factory=list)
