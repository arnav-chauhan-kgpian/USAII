"""
Sentinel — Application Copilot.

After eligibility, this layer helps citizens actually GET the benefit:
    Upload docs → OCR + classify → Verify → Cross-check vs profile →
    Detect missing → Pre-fill forms → Track timeline → Coach next actions

Subsystems:
    ocr/          GPT-4.1 Vision OCR + classification + field extraction
    documents/    Verifier (expired, blurry, missing pages, duplicate, mismatch)
    forms/        FormFiller with safety guards (never autofill SSN/signature/PIN)
    copilot/      Orchestrator + AI Coach
    timeline/     Stage progression, deadlines, renewal reminders
    validators/   Document quality validation
"""
from .schemas.documents import (
    DocumentType, DocumentStatus, ExtractedFields, ExtractionResult,
    DocumentClassification, VerificationFinding, DocumentVerificationReport,
    Contradiction, DocumentUpload,
)
from .schemas.checklist import (
    ChecklistItem, ChecklistItemStatus, ApplicationChecklist, NextBestAction,
)
from .schemas.form import (
    FormField, FormSection, FilledForm, AutofillReport,
)
from .schemas.timeline import (
    TimelineStage, TimelineEvent, ApplicationTimeline, RenewalReminder,
)
from .schemas.coach import CoachAdvice, CoachTip

from .ocr.document_ocr import DocumentOCR
from .ocr.classifier import DocumentClassifier
from .ocr.field_extractor import FieldExtractor

from .documents.verifier import DocumentVerifier
from .documents.contradiction_detector import ContradictionDetector

from .forms.form_filler import FormFiller, AUTOFILL_BLACKLIST
from .forms.form_templates import get_form_template

from .copilot.application_copilot import ApplicationCopilot
from .copilot.checklist_generator import ChecklistGenerator
from .copilot.ai_coach import AICoach

from .timeline.timeline_engine import TimelineEngine
from .validators.quality_validator import QualityValidator

__all__ = [
    # Schemas
    "DocumentType", "DocumentStatus", "ExtractedFields", "ExtractionResult",
    "DocumentClassification", "VerificationFinding", "DocumentVerificationReport",
    "Contradiction", "DocumentUpload",
    "ChecklistItem", "ChecklistItemStatus", "ApplicationChecklist", "NextBestAction",
    "FormField", "FormSection", "FilledForm", "AutofillReport",
    "TimelineStage", "TimelineEvent", "ApplicationTimeline", "RenewalReminder",
    "CoachAdvice", "CoachTip",
    # Modules
    "DocumentOCR", "DocumentClassifier", "FieldExtractor",
    "DocumentVerifier", "ContradictionDetector",
    "FormFiller", "AUTOFILL_BLACKLIST", "get_form_template",
    "ApplicationCopilot", "ChecklistGenerator", "AICoach",
    "TimelineEngine",
    "QualityValidator",
]
