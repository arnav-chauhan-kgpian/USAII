"""
ContradictionDetector — cross-checks document fields against citizen profile.

When the citizen says one thing and the document says another, this detector
surfaces it BEFORE the application is submitted. Outputs Contradiction objects
that feed into the confidence engine and the AI Coach.

Example:
    Citizen: annual_income = $28,000
    Tax return:   adjusted_gross_income = $44,000
    → Contradiction (delta_pct = 57%, impact = "high", severity = "blocking")
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any

from ..schemas.documents import (
    Contradiction, ExtractionResult, DocumentType, ExtractedFields,
)

logger = logging.getLogger(__name__)


# ─── Field cross-walks: profile field → document field(s) ───────────────────

# Each profile field maps to a list of (document_type, extracted_field_path, comparator).
# comparator: 'numeric_pct' (default) | 'string_exact' | 'date_exact' | 'string_fuzzy'
PROFILE_TO_DOC: dict[str, list[tuple[DocumentType, str, str]]] = {
    "annual_income": [
        (DocumentType.TAX_RETURN, "adjusted_gross_income", "numeric_pct"),
        (DocumentType.TAX_RETURN, "total_income", "numeric_pct"),
    ],
    "monthly_income": [
        (DocumentType.PAY_STUB, "income_gross", "monthly_from_paystub"),
    ],
    "first_name": [
        (DocumentType.DRIVERS_LICENSE, "first_name", "string_fuzzy"),
        (DocumentType.PASSPORT, "first_name", "string_fuzzy"),
        (DocumentType.STATE_ID, "first_name", "string_fuzzy"),
        (DocumentType.BIRTH_CERTIFICATE, "first_name", "string_fuzzy"),
    ],
    "last_name": [
        (DocumentType.DRIVERS_LICENSE, "last_name", "string_fuzzy"),
        (DocumentType.PASSPORT, "last_name", "string_fuzzy"),
        (DocumentType.STATE_ID, "last_name", "string_fuzzy"),
        (DocumentType.BIRTH_CERTIFICATE, "last_name", "string_fuzzy"),
    ],
    "date_of_birth": [
        (DocumentType.DRIVERS_LICENSE, "date_of_birth", "date_exact"),
        (DocumentType.PASSPORT, "date_of_birth", "date_exact"),
        (DocumentType.STATE_ID, "date_of_birth", "date_exact"),
        (DocumentType.BIRTH_CERTIFICATE, "date_of_birth", "date_exact"),
    ],
    "zip_code": [
        (DocumentType.DRIVERS_LICENSE, "zip_code", "string_exact"),
        (DocumentType.UTILITY_BILL, "zip_code", "string_exact"),
        (DocumentType.BANK_STATEMENT, "zip_code", "string_exact"),
    ],
    "state_of_residence": [
        (DocumentType.DRIVERS_LICENSE, "state", "string_exact"),
        (DocumentType.UTILITY_BILL, "state", "string_exact"),
    ],
}


NUMERIC_TOLERANCE_PCT = 0.10   # within 10% is acceptable
NUMERIC_BLOCKING_PCT  = 0.25   # >25% off is blocking
STRING_FUZZY_THRESHOLD = 0.80  # Levenshtein-ratio-ish


class ContradictionDetector:
    """Detect contradictions between citizen-provided profile and document data."""

    def __init__(
        self,
        numeric_tolerance: float = NUMERIC_TOLERANCE_PCT,
        numeric_blocking: float = NUMERIC_BLOCKING_PCT,
    ):
        self.tolerance = numeric_tolerance
        self.blocking = numeric_blocking

    def detect(
        self,
        citizen_profile: Any,
        extractions: list[ExtractionResult],
    ) -> list[Contradiction]:
        """Run all cross-walks. Returns sorted list of contradictions."""
        contradictions: list[Contradiction] = []

        for profile_field, mappings in PROFILE_TO_DOC.items():
            citizen_value = _get_field(citizen_profile, profile_field)
            if citizen_value is None:
                continue

            for doc_type, doc_field, comparator in mappings:
                for extraction in extractions:
                    if extraction.classification.detected_type != doc_type:
                        continue
                    doc_value = self._get_doc_value(extraction.extracted, doc_field, comparator)
                    if doc_value is None:
                        continue

                    contradiction = self._compare(
                        profile_field=profile_field,
                        citizen_value=citizen_value,
                        doc_value=doc_value,
                        doc_type=doc_type,
                        document_id=extraction.document_id,
                        comparator=comparator,
                    )
                    if contradiction is not None:
                        contradictions.append(contradiction)

        # Sort: blocking > warning > info; then by delta_pct desc
        severity_order = {"blocking": 0, "warning": 1, "info": 2}
        contradictions.sort(
            key=lambda c: (severity_order.get(c.severity, 99), -(c.delta_pct or 0)),
        )
        return contradictions

    # ─── Field accessors ─────────────────────────────────────────────────────

    @staticmethod
    def _get_doc_value(extracted: ExtractedFields, field_path: str, comparator: str) -> Any:
        if comparator == "monthly_from_paystub":
            gross = getattr(extracted, "income_gross", None)
            period = getattr(extracted, "income_period", None)
            if gross is None or period is None:
                return None
            multiplier = {"weekly": 4.333, "biweekly": 2.167, "monthly": 1.0, "annual": 1 / 12}.get(period)
            return gross * multiplier if multiplier else None
        return getattr(extracted, field_path, None)

    # ─── Comparators ─────────────────────────────────────────────────────────

    def _compare(
        self,
        *,
        profile_field: str,
        citizen_value: Any,
        doc_value: Any,
        doc_type: DocumentType,
        document_id: str,
        comparator: str,
    ) -> Contradiction | None:
        try:
            if comparator in ("numeric_pct", "monthly_from_paystub"):
                return self._compare_numeric(
                    profile_field, citizen_value, doc_value, doc_type, document_id,
                )
            if comparator == "string_exact":
                return self._compare_string_exact(
                    profile_field, citizen_value, doc_value, doc_type, document_id,
                )
            if comparator == "string_fuzzy":
                return self._compare_string_fuzzy(
                    profile_field, citizen_value, doc_value, doc_type, document_id,
                )
            if comparator == "date_exact":
                return self._compare_date(
                    profile_field, citizen_value, doc_value, doc_type, document_id,
                )
        except Exception:
            logger.exception("contradiction_detector.compare_error",
                             extra={"field": profile_field, "comparator": comparator})
        return None

    def _compare_numeric(
        self, field: str, cv: Any, dv: Any,
        doc_type: DocumentType, document_id: str,
    ) -> Contradiction | None:
        cv_f, dv_f = float(cv), float(dv)
        if dv_f == 0 and cv_f == 0:
            return None
        delta_pct = abs(cv_f - dv_f) / max(abs(cv_f), abs(dv_f), 1.0)
        if delta_pct <= self.tolerance:
            return None
        severity = "blocking" if delta_pct >= self.blocking else "warning"
        impact = "high" if delta_pct >= self.blocking else "potential"
        return Contradiction(
            field=field, citizen_provided=cv_f, document_says=dv_f,
            document_id=document_id, document_type=doc_type,
            severity=severity, delta_pct=round(delta_pct, 4),
            impact_on_eligibility=impact,
            description=(
                f"You reported {field}=${cv_f:,.0f}, but the {doc_type.value.replace('_',' ')} "
                f"shows ${dv_f:,.0f} ({delta_pct:.0%} difference)."
            ),
            suggested_resolution=(
                f"Please confirm: is the figure on the document correct, or has your situation changed since then? "
                f"If both are valid, explain the difference (e.g. job loss, bonus)."
            ),
        )

    @staticmethod
    def _compare_string_exact(
        field: str, cv: Any, dv: Any,
        doc_type: DocumentType, document_id: str,
    ) -> Contradiction | None:
        cv_s, dv_s = str(cv).strip().upper(), str(dv).strip().upper()
        if cv_s == dv_s:
            return None
        return Contradiction(
            field=field, citizen_provided=cv, document_says=dv,
            document_id=document_id, document_type=doc_type,
            severity="warning", delta_pct=None, impact_on_eligibility="potential",
            description=f"You said {field}='{cv}', document says '{dv}'.",
            suggested_resolution=f"Confirm which value is current. Update your profile if needed.",
        )

    @staticmethod
    def _compare_string_fuzzy(
        field: str, cv: Any, dv: Any,
        doc_type: DocumentType, document_id: str,
    ) -> Contradiction | None:
        from difflib import SequenceMatcher
        cv_s, dv_s = str(cv).strip().lower(), str(dv).strip().lower()
        if cv_s == dv_s:
            return None
        ratio = SequenceMatcher(None, cv_s, dv_s).ratio()
        if ratio >= STRING_FUZZY_THRESHOLD:
            return None  # close enough (e.g. typo)
        severity = "blocking" if ratio < 0.5 else "warning"
        return Contradiction(
            field=field, citizen_provided=cv, document_says=dv,
            document_id=document_id, document_type=doc_type,
            severity=severity, delta_pct=round(1.0 - ratio, 4),
            impact_on_eligibility="potential",
            description=f"You said {field}='{cv}', document says '{dv}' (similarity {ratio:.0%}).",
            suggested_resolution=(
                f"Confirm spelling. If you've changed your name (marriage, etc.), "
                f"upload supporting documentation."
            ),
        )

    @staticmethod
    def _compare_date(
        field: str, cv: Any, dv: Any,
        doc_type: DocumentType, document_id: str,
    ) -> Contradiction | None:
        cv_d = _coerce_date(cv)
        dv_d = _coerce_date(dv)
        if cv_d is None or dv_d is None or cv_d == dv_d:
            return None
        return Contradiction(
            field=field, citizen_provided=cv_d.isoformat(), document_says=dv_d.isoformat(),
            document_id=document_id, document_type=doc_type,
            severity="blocking", delta_pct=None,
            impact_on_eligibility="high",
            description=(
                f"You said {field}={cv_d.isoformat()}, but the document shows {dv_d.isoformat()}."
            ),
            suggested_resolution=(
                "This is likely a typo on the profile. Double-check and correct the entry."
            ),
        )


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _get_field(obj: Any, path: str) -> Any:
    """Safe attribute / dict access."""
    if obj is None:
        return None
    if hasattr(obj, path):
        v = getattr(obj, path)
        return v.value if hasattr(v, "value") and hasattr(v, "name") else v
    if isinstance(obj, dict):
        return obj.get(path)
    return None


def _coerce_date(v: Any) -> date | None:
    if isinstance(v, date):
        return v
    if isinstance(v, str):
        try:
            return date.fromisoformat(v)
        except ValueError:
            return None
    return None
