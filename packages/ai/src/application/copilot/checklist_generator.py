"""
ChecklistGenerator — produces the document checklist + next-best-actions.

Inputs:
- Program code + required documents
- Uploaded documents + their verification status
- Citizen profile (to compute priority)

Output: ApplicationChecklist with prioritized NextBestAction items.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from ..schemas.checklist import (
    ApplicationChecklist, ChecklistItem, ChecklistItemStatus, NextBestAction,
)
from ..schemas.documents import (
    DocumentVerificationReport, DocumentStatus, DocumentType, ExtractionResult,
)


# ─── Document metadata: friendly labels + examples ───────────────────────────

DOC_METADATA: dict[str, dict[str, Any]] = {
    "government_id": {
        "label": "Government-issued ID",
        "examples": ["Driver's License", "State ID", "Passport"],
        "alternatives": ["drivers_license", "passport", "state_id"],
        "estimated_minutes": 2,
    },
    "drivers_license": {
        "label": "Driver's License",
        "examples": ["Driver's license — front side"],
        "alternatives": ["state_id", "passport"],
        "estimated_minutes": 2,
    },
    "passport": {
        "label": "Passport",
        "examples": ["Passport biographic page"],
        "alternatives": ["drivers_license", "state_id"],
        "estimated_minutes": 2,
    },
    "state_id": {
        "label": "State ID",
        "examples": ["State-issued ID card"],
        "alternatives": ["drivers_license", "passport"],
        "estimated_minutes": 2,
    },
    "proof_of_income": {
        "label": "Proof of Income",
        "examples": ["Most recent pay stubs (30 days)", "Last year's tax return", "Unemployment benefit letter"],
        "alternatives": ["pay_stub", "tax_return", "unemployment_letter"],
        "estimated_minutes": 5,
    },
    "pay_stub": {
        "label": "Pay Stub",
        "examples": ["Most recent pay stub (last 30 days)"],
        "alternatives": ["tax_return", "proof_of_income"],
        "estimated_minutes": 3,
    },
    "tax_return": {
        "label": "Tax Return",
        "examples": ["Form 1040 from last year, all pages"],
        "alternatives": ["proof_of_income"],
        "estimated_minutes": 5,
    },
    "bank_statement": {
        "label": "Bank Statement",
        "examples": ["Most recent statement (last 30 days), all pages"],
        "estimated_minutes": 5,
    },
    "utility_bill": {
        "label": "Utility Bill",
        "examples": ["Electric, gas, or water bill (last 60 days)"],
        "alternatives": ["lease_agreement", "mortgage_statement"],
        "estimated_minutes": 2,
    },
    "proof_of_residence": {
        "label": "Proof of Residence",
        "examples": ["Utility bill", "Lease", "Mortgage statement"],
        "alternatives": ["utility_bill", "lease_agreement", "mortgage_statement"],
        "estimated_minutes": 2,
    },
    "lease_agreement": {
        "label": "Lease Agreement",
        "examples": ["Current signed lease, all pages"],
        "alternatives": ["utility_bill", "mortgage_statement"],
        "estimated_minutes": 5,
    },
    "social_security_card": {
        "label": "Social Security Card",
        "examples": ["Original or copy"],
        "estimated_minutes": 1,
    },
    "birth_certificate": {
        "label": "Birth Certificate",
        "examples": ["Original or certified copy"],
        "estimated_minutes": 2,
    },
    "medical_records": {
        "label": "Medical Records",
        "examples": ["Doctor reports", "Disability evaluation", "Hospital records"],
        "estimated_minutes": 10,
    },
    "veteran_discharge_papers": {
        "label": "DD-214 (Discharge Papers)",
        "examples": ["DD-214 Member 4 copy showing character of service"],
        "estimated_minutes": 3,
    },
    "immigration_documents": {
        "label": "Immigration Documents",
        "examples": ["Permanent Resident Card", "I-94", "Asylum approval"],
        "estimated_minutes": 3,
    },
}


class ChecklistGenerator:
    """Generates the checklist for a single benefit application."""

    def generate(
        self,
        *,
        program_code: str,
        benefit_id: str,
        program_name: str | None,
        required_document_types: list[str],
        optional_document_types: list[str] | None = None,
        uploaded_documents: list[ExtractionResult] | None = None,
        verification_reports: list[DocumentVerificationReport] | None = None,
        application_id: str | None = None,
    ) -> ApplicationChecklist:
        """Build a full ApplicationChecklist."""
        optional_document_types = optional_document_types or []
        uploaded_documents = uploaded_documents or []
        verification_reports = verification_reports or []

        # Index uploaded docs by document type
        uploads_by_type: dict[str, ExtractionResult] = {
            r.classification.detected_type.value: r for r in uploaded_documents
        }
        # Index verifications by extraction_id
        verifications_by_extraction: dict[str, DocumentVerificationReport] = {
            v.extraction_id: v for v in verification_reports
        }

        items: list[ChecklistItem] = []
        priority = 1
        for doc_type_code in required_document_types:
            item = self._build_item(
                doc_type_code=doc_type_code, required=True, blocking=True,
                priority=priority,
                uploads_by_type=uploads_by_type,
                verifications_by_extraction=verifications_by_extraction,
            )
            items.append(item)
            priority += 1

        for doc_type_code in optional_document_types:
            item = self._build_item(
                doc_type_code=doc_type_code, required=False, blocking=False,
                priority=priority,
                uploads_by_type=uploads_by_type,
                verifications_by_extraction=verifications_by_extraction,
            )
            items.append(item)
            priority += 1

        # Aggregates
        total = len(items)
        verified = sum(1 for i in items if i.status == ChecklistItemStatus.VERIFIED)
        pending = sum(1 for i in items if i.status == ChecklistItemStatus.PENDING)
        blocking_remaining = sum(
            1 for i in items
            if i.blocking and i.status not in (ChecklistItemStatus.VERIFIED,)
        )
        completion_pct = round(100 * verified / total, 1) if total else 0.0
        estimated_minutes = sum(
            i.estimated_minutes or 0 for i in items
            if i.status in (ChecklistItemStatus.PENDING, ChecklistItemStatus.REJECTED, ChecklistItemStatus.EXPIRED)
        )

        # Next best actions
        next_actions = self._build_next_actions(items, program_code, application_id)

        # Warnings
        warnings: list[str] = []
        if any(i.status == ChecklistItemStatus.EXPIRED for i in items):
            warnings.append("One or more documents have expired and need re-uploading.")
        if any(i.status == ChecklistItemStatus.REJECTED for i in items):
            warnings.append("Some documents couldn't be verified. Re-uploading should resolve this.")
        if any(i.status == ChecklistItemStatus.NEEDS_REVIEW for i in items):
            warnings.append("Some documents need a quick review before they're accepted.")

        return ApplicationChecklist(
            checklist_id=f"chk_{uuid.uuid4().hex[:10]}",
            application_id=application_id,
            benefit_id=benefit_id,
            program_code=program_code,
            program_name=program_name,
            items=items,
            next_actions=next_actions,
            total_items=total,
            verified_items=verified,
            pending_items=pending,
            blocking_items_remaining=blocking_remaining,
            completion_pct=completion_pct,
            estimated_minutes_remaining=estimated_minutes,
            ready_to_submit=blocking_remaining == 0,
            warnings=warnings,
        )

    # ─── Item builder ────────────────────────────────────────────────────────

    def _build_item(
        self,
        *,
        doc_type_code: str,
        required: bool,
        blocking: bool,
        priority: int,
        uploads_by_type: dict[str, ExtractionResult],
        verifications_by_extraction: dict[str, DocumentVerificationReport],
    ) -> ChecklistItem:
        meta = DOC_METADATA.get(doc_type_code, {})
        label = meta.get("label", doc_type_code.replace("_", " ").title())
        examples = meta.get("examples", [])
        alternatives = meta.get("alternatives", [])
        estimated_minutes = meta.get("estimated_minutes", 3)

        # Find an uploaded match — either exact or via alternatives
        upload = uploads_by_type.get(doc_type_code)
        if upload is None:
            for alt in alternatives:
                if alt in uploads_by_type:
                    upload = uploads_by_type[alt]
                    break

        if upload is None:
            return ChecklistItem(
                item_id=f"item_{doc_type_code}",
                document_type=doc_type_code,
                label=label,
                examples=examples,
                alternatives=alternatives,
                required=required,
                blocking=blocking,
                priority=priority,
                estimated_minutes=estimated_minutes,
                status=ChecklistItemStatus.PENDING,
                why_blocking="Required to verify your eligibility." if blocking else None,
            )

        # Resolve verification status
        verification = verifications_by_extraction.get(upload.extraction_id)
        status, why = self._verification_to_checklist_status(verification)

        return ChecklistItem(
            item_id=f"item_{doc_type_code}",
            document_type=doc_type_code,
            label=label,
            examples=examples,
            alternatives=alternatives,
            required=required,
            blocking=blocking,
            priority=priority,
            estimated_minutes=estimated_minutes if status != ChecklistItemStatus.VERIFIED else None,
            status=status,
            document_id=upload.document_id,
            why_blocking=why,
        )

    @staticmethod
    def _verification_to_checklist_status(
        verification: DocumentVerificationReport | None,
    ) -> tuple[ChecklistItemStatus, str | None]:
        if verification is None:
            return ChecklistItemStatus.UPLOADED, None
        mapping = {
            DocumentStatus.UPLOADED:     (ChecklistItemStatus.UPLOADED, None),
            DocumentStatus.PROCESSING:   (ChecklistItemStatus.PROCESSING, None),
            DocumentStatus.VERIFIED:     (ChecklistItemStatus.VERIFIED, None),
            DocumentStatus.REJECTED:     (ChecklistItemStatus.REJECTED, verification.next_action),
            DocumentStatus.NEEDS_REVIEW: (ChecklistItemStatus.NEEDS_REVIEW, verification.next_action),
            DocumentStatus.EXPIRED:      (ChecklistItemStatus.EXPIRED, verification.next_action),
            DocumentStatus.LOW_QUALITY:  (ChecklistItemStatus.REJECTED, verification.next_action),
            DocumentStatus.DUPLICATE:    (ChecklistItemStatus.NEEDS_REVIEW, verification.next_action),
        }
        return mapping.get(verification.status, (ChecklistItemStatus.UPLOADED, None))

    # ─── Next-best-actions ───────────────────────────────────────────────────

    def _build_next_actions(
        self,
        items: list[ChecklistItem],
        program_code: str,
        application_id: str | None,
    ) -> list[NextBestAction]:
        actions: list[NextBestAction] = []
        priority = 1

        # Priority 1: re-upload anything blocking and rejected/expired
        for item in items:
            if item.blocking and item.status in (
                ChecklistItemStatus.REJECTED, ChecklistItemStatus.EXPIRED,
            ):
                actions.append(NextBestAction(
                    action_id=f"reupload_{item.document_type}",
                    title=f"Re-upload your {item.label}",
                    rationale=item.why_blocking or "The previous upload couldn't be verified.",
                    cta_label="Re-upload",
                    cta_route=f"/documents?type={item.document_type}",
                    priority=priority, estimated_minutes=item.estimated_minutes,
                    icon_hint="Upload", blocking=True,
                ))
                priority += 1

        # Priority 2: upload missing blocking docs
        for item in items:
            if item.blocking and item.status == ChecklistItemStatus.PENDING:
                actions.append(NextBestAction(
                    action_id=f"upload_{item.document_type}",
                    title=f"Upload your {item.label}",
                    rationale=f"Required to apply for {program_code}.",
                    cta_label="Upload now",
                    cta_route=f"/documents?type={item.document_type}",
                    priority=priority, estimated_minutes=item.estimated_minutes,
                    icon_hint="Upload", blocking=True,
                ))
                priority += 1

        # Priority 3: review docs that need review
        for item in items:
            if item.status == ChecklistItemStatus.NEEDS_REVIEW:
                actions.append(NextBestAction(
                    action_id=f"review_{item.document_type}",
                    title=f"Quick review: {item.label}",
                    rationale="The document was uploaded but needs your confirmation.",
                    cta_label="Review", cta_route=f"/documents/{item.document_id}",
                    priority=priority, estimated_minutes=2,
                    icon_hint="Eye", blocking=False,
                ))
                priority += 1

        # Priority 4: ready to submit
        no_pending_blocking = not any(
            i.blocking and i.status not in (ChecklistItemStatus.VERIFIED,) for i in items
        )
        if no_pending_blocking:
            actions.append(NextBestAction(
                action_id="review_and_submit",
                title="Review and submit your application",
                rationale="All required documents are verified — you're ready to submit.",
                cta_label="Review & submit",
                cta_route=f"/applications/{application_id or 'new'}/review",
                priority=priority, estimated_minutes=10,
                icon_hint="Send", blocking=False,
            ))

        # Priority N: optional uploads (lower priority)
        for item in items:
            if not item.required and item.status == ChecklistItemStatus.PENDING:
                actions.append(NextBestAction(
                    action_id=f"upload_optional_{item.document_type}",
                    title=f"Optional: upload {item.label}",
                    rationale="Can speed up processing or improve approval likelihood.",
                    cta_label="Upload", cta_route=f"/documents?type={item.document_type}",
                    priority=priority + 100, estimated_minutes=item.estimated_minutes,
                    icon_hint="Plus", blocking=False,
                ))

        return actions
