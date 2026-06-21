"""
FormFiller — safely autofills benefit application forms.

Safety guarantees:
1. **Never autofill sensitive fields** (SSN, signature, PIN, password, bank PIN).
2. **Never fabricate values.** If no source, leave blank with `source="blank"`.
3. **Confidence tracked per field.** Fields with confidence < 0.85 are flagged `needs_review`.
4. **Provenance recorded.** Every filled field knows where it came from.

The user always gets a chance to review before submission — autofill is a
starting point, not a final answer.
"""
from __future__ import annotations

import logging
import uuid
from typing import Any

from ..schemas.documents import DocumentType, ExtractionResult
from ..schemas.form import FormField, FormSection, FilledForm, AutofillReport

logger = logging.getLogger(__name__)


# ─── Hard blocklist — NEVER autofill ─────────────────────────────────────────

AUTOFILL_BLACKLIST: set[str] = {
    # Field IDs
    "ssn", "social_security_number", "ssn_full",
    "signature", "signature_image", "esignature",
    "pin", "pin_code", "atm_pin", "bank_pin",
    "password", "passcode",
    "bank_account_number", "bank_routing_number",
    "credit_card", "credit_card_number", "cvv", "card_security_code",
}

# Field TYPES that are always sensitive
AUTOFILL_SENSITIVE_TYPES: set[str] = {
    "ssn", "signature", "password", "pin",
}

# Per-document-type cross-walk: document field → multiple possible form field IDs
DOC_FIELD_TO_FORM_FIELDS: dict[str, list[str]] = {
    "first_name": ["first_name"],
    "last_name": ["last_name"],
    "middle_name": ["middle_name"],
    "date_of_birth": ["date_of_birth", "dob"],
    "address_line_1": ["address_line_1", "street_address"],
    "city": ["city"],
    "state": ["state"],
    "zip_code": ["zip_code", "zip", "postal_code"],
    "income_gross": ["monthly_gross_income", "gross_income"],
    "adjusted_gross_income": ["annual_gross_income", "agi"],
    "total_income": ["annual_gross_income", "total_income"],
    "employer_name": ["employer_name", "employer"],
    "bank_name": ["bank_name"],
    "account_balance": ["liquid_resources", "account_balance"],
    "issuing_authority": ["state"],
    "expiry_date": ["id_expiry"],
}

CONFIDENCE_REVIEW_THRESHOLD = 0.85
CONFIDENCE_MIN_TO_FILL      = 0.40


class FormFiller:
    """
    Autofills a form template from citizen profile + extracted documents.

    Safety + confidence are the central design concerns. Every output field
    knows where its value came from and how confident the engine is in it.
    """

    def __init__(
        self,
        confidence_review_threshold: float = CONFIDENCE_REVIEW_THRESHOLD,
        confidence_min_to_fill: float = CONFIDENCE_MIN_TO_FILL,
    ):
        self.review_threshold = confidence_review_threshold
        self.min_confidence = confidence_min_to_fill

    # ─── Main entry point ────────────────────────────────────────────────────

    def fill(
        self,
        *,
        sections: list[FormSection],
        citizen_profile: Any,
        extractions: list[ExtractionResult] | None = None,
        program_code: str,
        benefit_id: str,
        form_id: str | None = None,
    ) -> tuple[FilledForm, AutofillReport]:
        """
        Fill a form. Returns (FilledForm, AutofillReport).

        - sections: form template (use `get_form_template(program_code)`)
        - citizen_profile: Pydantic model or dict with the citizen's intake data
        - extractions: optional list of OCR results for docs the citizen uploaded
        """
        form_id = form_id or f"form_{uuid.uuid4().hex[:10]}"
        report = AutofillReport(form_id=form_id)
        extractions = extractions or []
        doc_field_index = self._build_document_field_index(extractions)

        filled_sections: list[FormSection] = []
        total_fields = 0
        filled_fields = 0
        sensitive_blanked = 0
        needs_review_count = 0
        confidence_sum = 0.0
        confidence_count = 0

        for section in sections:
            new_fields: list[FormField] = []
            section_filled = 0

            for field in section.fields:
                total_fields += 1
                new_field = field.model_copy(deep=True)
                self._fill_field(new_field, citizen_profile, doc_field_index, report)

                if new_field.value is not None and new_field.value != "":
                    filled_fields += 1
                    section_filled += 1
                if new_field.sensitive and new_field.value is None:
                    sensitive_blanked += 1
                if new_field.needs_review:
                    needs_review_count += 1
                if new_field.confidence is not None:
                    confidence_sum += new_field.confidence
                    confidence_count += 1

                new_fields.append(new_field)

            new_section = FormSection(
                section_id=section.section_id,
                section_title=section.section_title,
                description=section.description,
                fields=new_fields,
                completion_pct=round(100 * section_filled / max(len(new_fields), 1), 1),
                completed=section_filled == len(new_fields),
            )
            filled_sections.append(new_section)

        report.autofilled_count = filled_fields
        report.blanked_sensitive_count = sensitive_blanked
        if sensitive_blanked > 0:
            report.warnings.append(
                f"{sensitive_blanked} sensitive field(s) intentionally left blank for citizen to fill in."
            )

        overall_pct = round(100 * filled_fields / max(total_fields, 1), 1)
        overall_conf = round(confidence_sum / max(confidence_count, 1), 4)

        filled = FilledForm(
            form_id=form_id, benefit_id=benefit_id, program_code=program_code,
            sections=filled_sections,
            total_fields=total_fields,
            filled_fields=filled_fields,
            sensitive_fields_left_blank=sensitive_blanked,
            fields_needing_review=needs_review_count,
            overall_completion_pct=overall_pct,
            overall_confidence=overall_conf,
            ready_for_review=overall_pct >= 80 and needs_review_count == 0,
        )
        return filled, report

    # ─── Single-field filling ────────────────────────────────────────────────

    def _fill_field(
        self,
        field: FormField,
        citizen_profile: Any,
        doc_field_index: dict[str, list[tuple[Any, float, str]]],
        report: AutofillReport,
    ) -> None:
        # SAFETY GATE: blacklist
        if field.field_id.lower() in AUTOFILL_BLACKLIST or field.field_type in AUTOFILL_SENSITIVE_TYPES:
            field.sensitive = True
            field.value = None
            field.source = "blank"
            field.confidence = None
            field.needs_review = True
            field.review_reason = "Sensitive field — must be entered by citizen."
            report.sensitive_skipped_field_ids.append(field.field_id)
            return
        if field.sensitive:
            field.value = None
            field.source = "blank"
            field.confidence = None
            field.needs_review = True
            field.review_reason = "Sensitive field — must be entered by citizen."
            report.sensitive_skipped_field_ids.append(field.field_id)
            return

        # SOURCE 1: citizen profile (preferred — usually highest confidence)
        if field.source_field:
            v, c = _get_path(citizen_profile, field.source_field)
            if v is not None:
                field.value = v
                field.confidence = c
                field.source = "profile"
                if c < self.review_threshold:
                    field.needs_review = True
                    field.review_reason = f"Profile extraction confidence is {c:.0%}."
                return

        # SOURCE 2: document extracted fields
        candidates = doc_field_index.get(field.field_id, [])
        if not candidates and field.source_document_field:
            # Allow explicit `doctype.field_name` source
            doc_type_str, _, doc_field = field.source_document_field.partition(".")
            candidates = doc_field_index.get(doc_field, [])

        if candidates:
            best_value, best_conf, best_doc_id = max(candidates, key=lambda x: x[1])
            if best_conf >= self.min_confidence:
                field.value = best_value
                field.confidence = best_conf
                field.source = f"document:{best_doc_id}"
                if best_conf < self.review_threshold:
                    field.needs_review = True
                    field.review_reason = f"OCR extraction confidence is {best_conf:.0%}."
                return
            else:
                report.skipped_low_confidence_count += 1
                report.skipped_field_ids.append(field.field_id)

        # SOURCE 3: blank
        field.value = None
        field.source = "blank"
        field.confidence = None
        if field.required:
            field.needs_review = True
            field.review_reason = "No source available — please fill in manually."
        report.skipped_no_source_count += 1
        if field.field_id not in report.skipped_field_ids:
            report.skipped_field_ids.append(field.field_id)

    # ─── Document field index ────────────────────────────────────────────────

    def _build_document_field_index(
        self, extractions: list[ExtractionResult],
    ) -> dict[str, list[tuple[Any, float, str]]]:
        """
        Build a reverse index: form_field_id → [(value, confidence, doc_id), ...]
        across all uploaded documents.
        """
        index: dict[str, list[tuple[Any, float, str]]] = {}
        for extraction in extractions:
            doc_id = extraction.document_id
            extracted = extraction.extracted

            for doc_field_name, form_field_ids in DOC_FIELD_TO_FORM_FIELDS.items():
                value = getattr(extracted, doc_field_name, None)
                if value is None:
                    continue

                # Per-field confidence if available, else doc overall
                fm = extracted.field_metadata.get(doc_field_name)
                conf = fm.confidence if fm else extraction.overall_confidence

                for form_field_id in form_field_ids:
                    index.setdefault(form_field_id, []).append((value, conf, doc_id))
        return index


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _get_path(obj: Any, path: str) -> tuple[Any, float]:
    """
    Resolve dotted path on a Pydantic model or dict.
    Returns (value, confidence). Confidence defaults to 0.95 for direct profile fields.
    """
    if obj is None:
        return None, 0.0
    current: Any = obj
    for part in path.split("."):
        if current is None:
            return None, 0.0
        if hasattr(current, part):
            current = getattr(current, part)
        elif isinstance(current, dict):
            current = current.get(part)
        else:
            return None, 0.0
    # Unwrap Enum
    if hasattr(current, "value") and hasattr(current, "name"):
        current = current.value

    # Per-field confidence from profile.field_confidences if available
    field_conf = getattr(obj, "field_confidences", None) or {}
    confidence = field_conf.get(path, getattr(obj, "confidence_score", 0.95))
    if not isinstance(confidence, (int, float)):
        confidence = 0.95
    return current, float(confidence)
