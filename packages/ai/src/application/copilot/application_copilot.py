"""
ApplicationCopilot — the top-level orchestrator.

Coordinates: QualityValidator → OCR → Verifier → ContradictionDetector →
ChecklistGenerator → FormFiller → TimelineEngine → AICoach.

Returns CopilotResult — everything the frontend needs to render the
application progress screen.
"""
from __future__ import annotations

import logging
from typing import Any
from pydantic import BaseModel, Field

from ..schemas.documents import (
    DocumentType, DocumentUpload, ExtractionResult,
    DocumentVerificationReport, Contradiction,
)
from ..schemas.checklist import ApplicationChecklist
from ..schemas.form import FilledForm, AutofillReport
from ..schemas.timeline import ApplicationTimeline, TimelineStage
from ..schemas.coach import CoachAdvice

from ..ocr.document_ocr import DocumentOCR
from ..documents.verifier import DocumentVerifier, InMemoryDuplicateRegistry
from ..documents.contradiction_detector import ContradictionDetector
from ..forms.form_filler import FormFiller
from ..forms.form_templates import get_form_template
from ..timeline.timeline_engine import TimelineEngine
from ..validators.quality_validator import QualityValidator, QualityIssue
from .checklist_generator import ChecklistGenerator
from .ai_coach import AICoach

logger = logging.getLogger(__name__)


# ─── Result type ─────────────────────────────────────────────────────────────

class DocumentProcessingResult(BaseModel):
    """Per-document result from process_document()."""
    document_id: str
    quality_issues: list[QualityIssue] = Field(default_factory=list)
    extraction: ExtractionResult | None = None
    verification: DocumentVerificationReport | None = None
    accepted: bool
    next_action: str | None = None


class CopilotResult(BaseModel):
    """Combined state — checklist, form, timeline, coaching, contradictions."""
    checklist: ApplicationChecklist
    filled_form: FilledForm | None = None
    autofill_report: AutofillReport | None = None
    timeline: ApplicationTimeline | None = None
    coach_advice: CoachAdvice | None = None
    contradictions: list[Contradiction] = Field(default_factory=list)


# ─── The copilot ─────────────────────────────────────────────────────────────

class ApplicationCopilot:
    """
    The orchestrator. Stateless — pass the current state in, get a new state out.

    Two main entry points:
        process_document()  — handle one document upload end-to-end
        build_state()       — assemble the full CopilotResult from current state
    """

    def __init__(
        self,
        *,
        ocr: DocumentOCR | None = None,
        verifier: DocumentVerifier | None = None,
        contradiction_detector: ContradictionDetector | None = None,
        form_filler: FormFiller | None = None,
        timeline_engine: TimelineEngine | None = None,
        checklist_generator: ChecklistGenerator | None = None,
        coach: AICoach | None = None,
        quality_validator: QualityValidator | None = None,
    ):
        self.ocr = ocr or DocumentOCR()
        self.verifier = verifier or DocumentVerifier(duplicate_registry=InMemoryDuplicateRegistry())
        self.contradiction_detector = contradiction_detector or ContradictionDetector()
        self.form_filler = form_filler or FormFiller()
        self.timeline_engine = timeline_engine or TimelineEngine()
        self.checklist_generator = checklist_generator or ChecklistGenerator()
        self.coach = coach or AICoach()
        self.quality_validator = quality_validator or QualityValidator()

    # ─── Document processing ─────────────────────────────────────────────────

    async def process_document(
        self,
        *,
        upload: DocumentUpload,
        file_bytes: bytes,
    ) -> DocumentProcessingResult:
        """
        Process a single document upload end-to-end:
            1. Pre-OCR quality validation
            2. OCR + classify + extract fields
            3. Verify (expired, blurry, mismatch, duplicate)
            4. Return structured result
        """
        # [1] Quality gate
        quality_issues = self.quality_validator.validate(
            file_size_bytes=upload.file_size_bytes,
            mime_type=upload.mime_type,
            file_bytes=file_bytes,
        )
        if any(i.severity == "blocking" for i in quality_issues):
            return DocumentProcessingResult(
                document_id=upload.document_id,
                quality_issues=quality_issues,
                extraction=None, verification=None,
                accepted=False,
                next_action=next(
                    (i.suggested_fix for i in quality_issues if i.severity == "blocking" and i.suggested_fix),
                    "Please re-upload the document.",
                ),
            )

        # [2] OCR + classify + extract
        extraction = await self.ocr.process(
            file_bytes,
            document_id=upload.document_id,
            mime_type=upload.mime_type,
            expected_type=upload.expected_document_type,
        )

        # [3] Verify
        verification = await self.verifier.verify(upload=upload, extraction=extraction)

        # Record in duplicate registry on acceptance (so re-uploads are detected next time)
        if verification.status.value not in ("rejected", "low_quality"):
            registry = self.verifier.duplicate_registry
            if hasattr(registry, "record"):
                await registry.record(upload.citizen_id, upload.sha256_hex, upload.document_id)

        return DocumentProcessingResult(
            document_id=upload.document_id,
            quality_issues=quality_issues,
            extraction=extraction,
            verification=verification,
            accepted=verification.is_acceptable,
            next_action=verification.next_action,
        )

    # ─── State assembly ──────────────────────────────────────────────────────

    def build_state(
        self,
        *,
        citizen_profile: Any,
        program_code: str,
        benefit_id: str,
        program_name: str | None = None,
        required_document_types: list[str],
        optional_document_types: list[str] | None = None,
        extractions: list[ExtractionResult] | None = None,
        verifications: list[DocumentVerificationReport] | None = None,
        existing_timeline: ApplicationTimeline | None = None,
        application_id: str | None = None,
    ) -> CopilotResult:
        """Assemble the full copilot state. Pure — safe to call as often as you want."""
        extractions = extractions or []
        verifications = verifications or []

        # [1] Contradictions
        contradictions = self.contradiction_detector.detect(citizen_profile, extractions)

        # [2] Checklist
        checklist = self.checklist_generator.generate(
            program_code=program_code, benefit_id=benefit_id, program_name=program_name,
            required_document_types=required_document_types,
            optional_document_types=optional_document_types,
            uploaded_documents=extractions,
            verification_reports=verifications,
            application_id=application_id,
        )

        # [3] Form fill
        filled_form: FilledForm | None = None
        autofill_report: AutofillReport | None = None
        template = get_form_template(program_code)
        if template is not None:
            filled_form, autofill_report = self.form_filler.fill(
                sections=template,
                citizen_profile=citizen_profile,
                extractions=extractions,
                program_code=program_code,
                benefit_id=benefit_id,
            )

        # [4] Timeline
        timeline = existing_timeline or self.timeline_engine.initialize(
            benefit_id=benefit_id,
            program_code=program_code,
            application_id=application_id,
        )
        new_stage = self._infer_stage(timeline, checklist, filled_form)
        if new_stage is not None and new_stage != timeline.current_stage:
            timeline = self.timeline_engine.transition(
                timeline, new_stage, actor="ai",
                description=self._stage_transition_description(new_stage, checklist),
            )

        # [5] Coach advice
        coach_advice = self.coach.coach(
            program_code=program_code, benefit_id=benefit_id,
            checklist=checklist, contradictions=contradictions,
            verification_reports=verifications,
            citizen_profile=citizen_profile,
        )

        return CopilotResult(
            checklist=checklist,
            filled_form=filled_form,
            autofill_report=autofill_report,
            timeline=timeline,
            coach_advice=coach_advice,
            contradictions=contradictions,
        )

    # ─── Stage inference ─────────────────────────────────────────────────────

    @staticmethod
    def _infer_stage(
        current: ApplicationTimeline,
        checklist: ApplicationChecklist,
        form: FilledForm | None,
    ) -> TimelineStage | None:
        """
        Infer the appropriate timeline stage based on checklist + form state.

        Won't roll the timeline backwards from a manually-set later stage
        (submitted / under_review / approved).
        """
        if current.current_stage in (
            TimelineStage.SUBMITTED, TimelineStage.UNDER_REVIEW,
            TimelineStage.APPROVED, TimelineStage.DENIED,
            TimelineStage.ADDITIONAL_INFO_NEEDED, TimelineStage.APPEAL_FILED,
        ):
            return None

        if checklist.ready_to_submit and form is not None and form.ready_for_review:
            return TimelineStage.READY_TO_SUBMIT

        if form is not None and form.filled_fields > 0:
            return TimelineStage.APPLICATION_STARTED

        if checklist.verified_items > 0 or checklist.pending_items < checklist.total_items:
            return TimelineStage.DOCUMENTS_GATHERING

        return None

    @staticmethod
    def _stage_transition_description(stage: TimelineStage, checklist: ApplicationChecklist) -> str:
        if stage == TimelineStage.DOCUMENTS_GATHERING:
            return f"{checklist.verified_items} of {checklist.total_items} documents verified."
        if stage == TimelineStage.APPLICATION_STARTED:
            return "Your application form is being pre-filled. Review when prompted."
        if stage == TimelineStage.READY_TO_SUBMIT:
            return "All documents verified — application ready for final review."
        return ""
