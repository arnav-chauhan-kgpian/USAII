"""
DocumentVerifier — runs after OCR to assess document validity & quality.

Checks:
- expired? (expiry_date < today)
- blurry / low quality? (OCR overall_confidence too low)
- missing pages? (multi-page doc with single page detected)
- type mismatch? (classifier disagrees with expected_type)
- duplicate? (same sha256 as a prior verified upload)
- outside expiry window? (e.g. utility bill > 60 days old)
"""
from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any, Protocol

from ..schemas.documents import (
    DocumentType, DocumentStatus, ExtractionResult,
    DocumentVerificationReport, VerificationFinding, DocumentUpload,
)

logger = logging.getLogger(__name__)


# ─── Doc-type-specific expectations ──────────────────────────────────────────

# Expiry window: how recent must the document be? (in days)
EXPIRY_WINDOW_DAYS: dict[DocumentType, int] = {
    DocumentType.PAY_STUB:           30,
    DocumentType.BANK_STATEMENT:     60,
    DocumentType.UTILITY_BILL:       60,
    DocumentType.UNEMPLOYMENT_LETTER: 90,
}

# Documents that expire and must be currently valid
HAS_EXPIRY_DATE: set[DocumentType] = {
    DocumentType.DRIVERS_LICENSE,
    DocumentType.PASSPORT,
    DocumentType.STATE_ID,
    DocumentType.VETERAN_ID,
    DocumentType.STUDENT_ID,
}

# Documents that typically have multiple pages
MULTI_PAGE_DOCS: set[DocumentType] = {
    DocumentType.TAX_RETURN,
    DocumentType.BANK_STATEMENT,
    DocumentType.MORTGAGE_STATEMENT,
}

LOW_QUALITY_OCR_THRESHOLD = 0.55
BLURRY_OCR_THRESHOLD      = 0.40
ACCEPTABLE_QUALITY_THRESHOLD = 0.60


# ─── Duplicate registry protocol ─────────────────────────────────────────────

class DuplicateRegistry(Protocol):
    """Any backend that can answer 'have we seen this content hash before?'."""
    async def has_duplicate(self, citizen_id: str, sha256_hex: str) -> str | None:
        """Returns the prior document_id if duplicate exists, else None."""
        ...


class InMemoryDuplicateRegistry:
    """Test/dev duplicate registry — tracks seen hashes per citizen."""

    def __init__(self):
        self._seen: dict[str, dict[str, str]] = {}  # citizen_id → {sha → doc_id}

    async def has_duplicate(self, citizen_id: str, sha256_hex: str) -> str | None:
        return self._seen.get(citizen_id, {}).get(sha256_hex)

    async def record(self, citizen_id: str, sha256_hex: str, document_id: str) -> None:
        self._seen.setdefault(citizen_id, {})[sha256_hex] = document_id


# ─── The verifier ────────────────────────────────────────────────────────────

class DocumentVerifier:
    """Verify a document upload + OCR result against quality and validity rules."""

    def __init__(
        self,
        duplicate_registry: DuplicateRegistry | None = None,
        today_fn: Any = None,
    ):
        self.duplicate_registry = duplicate_registry or InMemoryDuplicateRegistry()
        self._today_fn = today_fn or date.today

    async def verify(
        self,
        upload: DocumentUpload,
        extraction: ExtractionResult,
    ) -> DocumentVerificationReport:
        """Run all verification checks. Returns the structured report."""
        findings: list[VerificationFinding] = []

        # [1] Quality / blurry
        findings.extend(self._check_quality(extraction))

        # [2] Type mismatch
        findings.extend(self._check_type_mismatch(upload, extraction))

        # [3] Expired document
        findings.extend(self._check_expired(upload, extraction))

        # [4] Outside expiry window (too old)
        findings.extend(self._check_outside_window(upload, extraction))

        # [5] Missing pages
        findings.extend(self._check_missing_pages(upload, extraction))

        # [6] Duplicate
        findings.extend(await self._check_duplicate(upload))

        # Determine final status + quality score
        status, quality_score, is_acceptable, next_action = self._resolve_status(findings, extraction)
        expires_in = self._days_until_expiry(extraction)

        return DocumentVerificationReport(
            document_id=upload.document_id,
            extraction_id=extraction.extraction_id,
            status=status,
            findings=findings,
            quality_score=quality_score,
            is_acceptable=is_acceptable,
            next_action=next_action,
            expires_in_days=expires_in,
        )

    # ─── Individual checks ──────────────────────────────────────────────────

    def _check_quality(self, extraction: ExtractionResult) -> list[VerificationFinding]:
        out: list[VerificationFinding] = []
        if extraction.overall_confidence < BLURRY_OCR_THRESHOLD:
            out.append(VerificationFinding(
                severity="blocking", code="BLURRY",
                description=(
                    f"OCR confidence is very low ({extraction.overall_confidence:.0%}). "
                    f"The image appears blurry or unreadable."
                ),
                suggested_fix="Re-upload a clearer photo in good lighting. Make sure all text is in focus.",
            ))
        elif extraction.overall_confidence < LOW_QUALITY_OCR_THRESHOLD:
            out.append(VerificationFinding(
                severity="warning", code="LOW_QUALITY",
                description=f"OCR confidence is {extraction.overall_confidence:.0%}. Some text may be misread.",
                suggested_fix="Re-uploading a higher-resolution scan would help confidence.",
            ))
        return out

    @staticmethod
    def _check_type_mismatch(
        upload: DocumentUpload,
        extraction: ExtractionResult,
    ) -> list[VerificationFinding]:
        if upload.expected_document_type is None:
            return []
        if extraction.classification.detected_type == DocumentType.UNKNOWN:
            return [VerificationFinding(
                severity="blocking", code="TYPE_MISMATCH",
                description=(
                    f"We couldn't identify this document. You said it would be "
                    f"'{upload.expected_document_type.value.replace('_', ' ')}', but the image "
                    f"isn't recognizable."
                ),
                suggested_fix="Make sure you're uploading the right document, and that the whole page is visible.",
            )]
        if extraction.classification.detected_type != upload.expected_document_type:
            detected = extraction.classification.detected_type.value.replace('_', ' ')
            expected = upload.expected_document_type.value.replace('_', ' ')
            return [VerificationFinding(
                severity="warning", code="TYPE_MISMATCH",
                description=(
                    f"You said this would be a {expected}, but it looks like a {detected} "
                    f"({extraction.classification.confidence:.0%} confidence)."
                ),
                suggested_fix=(
                    f"If this is actually a {expected}, you can confirm. "
                    f"Otherwise upload the correct file."
                ),
            )]
        return []

    def _check_expired(
        self,
        upload: DocumentUpload,
        extraction: ExtractionResult,
    ) -> list[VerificationFinding]:
        doc_type = extraction.classification.detected_type
        if doc_type not in HAS_EXPIRY_DATE:
            return []
        expiry = extraction.extracted.expiry_date
        if expiry is None:
            return []
        today = self._today_fn()
        if expiry < today:
            days_ago = (today - expiry).days
            return [VerificationFinding(
                severity="blocking", code="EXPIRED",
                description=f"This document expired {days_ago} days ago (on {expiry.isoformat()}).",
                affected_field="expiry_date",
                suggested_fix="You'll need to upload a current, valid version.",
            )]
        if (expiry - today).days <= 30:
            return [VerificationFinding(
                severity="warning", code="EXPIRES_SOON",
                description=f"This document expires in {(expiry - today).days} days (on {expiry.isoformat()}).",
                affected_field="expiry_date",
                suggested_fix="Consider renewing before submitting your application.",
            )]
        return []

    def _check_outside_window(
        self,
        upload: DocumentUpload,
        extraction: ExtractionResult,
    ) -> list[VerificationFinding]:
        doc_type = extraction.classification.detected_type
        window = EXPIRY_WINDOW_DAYS.get(doc_type)
        if window is None:
            return []
        issue_date = extraction.extracted.issue_date
        if issue_date is None:
            return []
        today = self._today_fn()
        age = (today - issue_date).days
        if age > window:
            return [VerificationFinding(
                severity="blocking", code="OUTSIDE_WINDOW",
                description=(
                    f"This {doc_type.value.replace('_', ' ')} is from {issue_date.isoformat()} "
                    f"({age} days old). Most programs require documents from the last {window} days."
                ),
                affected_field="issue_date",
                suggested_fix=f"Upload a more recent {doc_type.value.replace('_', ' ')} (last {window} days).",
            )]
        return []

    @staticmethod
    def _check_missing_pages(
        upload: DocumentUpload,
        extraction: ExtractionResult,
    ) -> list[VerificationFinding]:
        doc_type = extraction.classification.detected_type
        if doc_type not in MULTI_PAGE_DOCS:
            return []
        if extraction.pages_detected < 2 and upload.page_count < 2:
            return [VerificationFinding(
                severity="warning", code="MISSING_PAGES",
                description=(
                    f"{doc_type.value.replace('_', ' ').title()} documents usually have multiple pages, "
                    f"but only 1 page was uploaded."
                ),
                suggested_fix="Make sure to upload all pages of the document.",
            )]
        return []

    async def _check_duplicate(self, upload: DocumentUpload) -> list[VerificationFinding]:
        prior = await self.duplicate_registry.has_duplicate(upload.citizen_id, upload.sha256_hex)
        if prior is None or prior == upload.document_id:
            return []
        return [VerificationFinding(
            severity="warning", code="DUPLICATE",
            description=f"This file was already uploaded earlier (document_id: {prior}).",
            suggested_fix="If you meant to upload a different file, please re-select it.",
        )]

    # ─── Status resolution ───────────────────────────────────────────────────

    @staticmethod
    def _resolve_status(
        findings: list[VerificationFinding],
        extraction: ExtractionResult,
    ) -> tuple[DocumentStatus, float, bool, str | None]:
        has_blocking = any(f.severity == "blocking" for f in findings)
        has_warning = any(f.severity == "warning" for f in findings)

        # Quality score: base on OCR confidence, penalize by findings
        quality = float(extraction.overall_confidence)
        for f in findings:
            quality -= 0.30 if f.severity == "blocking" else 0.10
        quality = max(0.0, min(1.0, quality))

        if has_blocking:
            # Specialize the status to the most informative finding
            for f in findings:
                if f.code == "EXPIRED":
                    return DocumentStatus.EXPIRED, quality, False, f.suggested_fix
                if f.code in ("BLURRY", "LOW_QUALITY"):
                    return DocumentStatus.LOW_QUALITY, quality, False, f.suggested_fix
                if f.code == "DUPLICATE":
                    return DocumentStatus.DUPLICATE, quality, False, f.suggested_fix
            return DocumentStatus.REJECTED, quality, False, findings[0].suggested_fix

        if has_warning:
            return (
                DocumentStatus.NEEDS_REVIEW, quality, quality >= ACCEPTABLE_QUALITY_THRESHOLD,
                findings[0].suggested_fix,
            )

        return DocumentStatus.VERIFIED, quality, True, None

    def _days_until_expiry(self, extraction: ExtractionResult) -> int | None:
        expiry = extraction.extracted.expiry_date
        if expiry is None:
            return None
        return (expiry - self._today_fn()).days
