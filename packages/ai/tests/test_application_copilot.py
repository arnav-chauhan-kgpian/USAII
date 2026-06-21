"""Unit tests for the Application Copilot."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock
import hashlib
import pytest

from src.application import (
    DocumentType, DocumentStatus, ExtractedFields, ExtractionResult,
    DocumentClassification, DocumentUpload, Contradiction,
    ChecklistItemStatus,
    FormFiller, AUTOFILL_BLACKLIST, get_form_template,
    ApplicationCopilot, ChecklistGenerator, AICoach,
    TimelineEngine, QualityValidator,
    DocumentVerifier, ContradictionDetector,
    TimelineStage,
)
from src.application.documents.verifier import InMemoryDuplicateRegistry
from src.application.schemas.documents import FieldExtraction


# ─── Fixtures ────────────────────────────────────────────────────────────────

class FakeProfile:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)
        self.confidence_score = kwargs.get("confidence_score", 0.95)
        self.field_confidences = kwargs.get("field_confidences", {})


@pytest.fixture
def jane():
    return FakeProfile(
        first_name="Jane", last_name="Doe", age=34,
        state_of_residence="CA", city="Los Angeles", zip_code="90210",
        address_line_1="123 Main St",
        household_size=3, number_of_children=2,
        annual_income=28000.0, monthly_income=2333.33,
        income_type="unemployed", citizenship_status="us_citizen",
        is_disabled=False, is_veteran=False, is_pregnant=False,
        date_of_birth=date(1990, 3, 15),
        marital_status="single", housing_status="rented",
    )


def make_extraction(
    *, document_id: str = "doc_1",
    detected_type: DocumentType = DocumentType.PAY_STUB,
    confidence: float = 0.92,
    overall_confidence: float = 0.91,
    extracted_kwargs: dict | None = None,
    field_metadata: dict[str, FieldExtraction] | None = None,
) -> ExtractionResult:
    extracted = ExtractedFields(**(extracted_kwargs or {}))
    if field_metadata:
        extracted.field_metadata = field_metadata
    return ExtractionResult(
        document_id=document_id,
        classification=DocumentClassification(
            detected_type=detected_type, confidence=confidence,
            rationale="test fixture",
        ),
        extracted=extracted,
        overall_confidence=overall_confidence,
    )


def make_upload(
    *, document_id: str = "doc_1", citizen_id: str = "c_1",
    file_size: int = 100_000, mime: str = "image/jpeg",
    expected_type: DocumentType | None = None,
    sha: str = "a" * 64,
) -> DocumentUpload:
    return DocumentUpload(
        document_id=document_id, citizen_id=citizen_id,
        expected_document_type=expected_type,
        storage_path=f"/store/{document_id}",
        original_filename="test.jpg",
        file_size_bytes=file_size, mime_type=mime,
        sha256_hex=sha,
    )


# ─── Quality Validator ───────────────────────────────────────────────────────

class TestQualityValidator:
    def test_clean_file_passes(self):
        v = QualityValidator()
        issues = v.validate(file_size_bytes=100_000, mime_type="image/jpeg")
        assert issues == []

    def test_too_small_blocking(self):
        v = QualityValidator()
        issues = v.validate(file_size_bytes=10, mime_type="image/jpeg")
        assert any(i.code == "FILE_TOO_SMALL" and i.severity == "blocking" for i in issues)

    def test_too_large_blocking(self):
        v = QualityValidator()
        issues = v.validate(file_size_bytes=20 * 1024 * 1024, mime_type="image/jpeg")
        assert any(i.code == "FILE_TOO_LARGE" for i in issues)

    def test_unsupported_type_blocking(self):
        v = QualityValidator()
        issues = v.validate(file_size_bytes=100_000, mime_type="application/zip")
        assert any(i.code == "UNSUPPORTED_TYPE" for i in issues)

    def test_magic_byte_jpeg(self):
        v = QualityValidator()
        # JPEG magic bytes
        jpeg_bytes = b"\xff\xd8\xff\xe0" + b"\x00" * 1000
        issues = v.validate(file_size_bytes=len(jpeg_bytes), mime_type="image/png", file_bytes=jpeg_bytes)
        # PNG header expected but content is JPEG → mismatch
        assert any(i.code == "MIME_MISMATCH" for i in issues)


# ─── Document Verifier ───────────────────────────────────────────────────────

class TestDocumentVerifier:
    @pytest.mark.asyncio
    async def test_clean_paystub_verified(self):
        verifier = DocumentVerifier()
        upload = make_upload(expected_type=DocumentType.PAY_STUB)
        extraction = make_extraction(
            detected_type=DocumentType.PAY_STUB,
            overall_confidence=0.91,
            extracted_kwargs={"issue_date": date.today() - timedelta(days=5)},
        )
        report = await verifier.verify(upload, extraction)
        assert report.status == DocumentStatus.VERIFIED
        assert report.is_acceptable is True

    @pytest.mark.asyncio
    async def test_blurry_blocked(self):
        verifier = DocumentVerifier()
        upload = make_upload()
        extraction = make_extraction(overall_confidence=0.25)
        report = await verifier.verify(upload, extraction)
        assert report.status == DocumentStatus.LOW_QUALITY
        assert report.is_acceptable is False
        assert any(f.code == "BLURRY" for f in report.findings)

    @pytest.mark.asyncio
    async def test_expired_blocked(self):
        verifier = DocumentVerifier()
        upload = make_upload(expected_type=DocumentType.DRIVERS_LICENSE)
        extraction = make_extraction(
            detected_type=DocumentType.DRIVERS_LICENSE,
            overall_confidence=0.95,
            extracted_kwargs={"expiry_date": date.today() - timedelta(days=30)},
        )
        report = await verifier.verify(upload, extraction)
        assert report.status == DocumentStatus.EXPIRED
        assert any(f.code == "EXPIRED" for f in report.findings)

    @pytest.mark.asyncio
    async def test_outside_window(self):
        verifier = DocumentVerifier()
        upload = make_upload()
        # Pay stub from 90 days ago — outside the 30-day window
        extraction = make_extraction(
            detected_type=DocumentType.PAY_STUB,
            overall_confidence=0.92,
            extracted_kwargs={"issue_date": date.today() - timedelta(days=90)},
        )
        report = await verifier.verify(upload, extraction)
        assert any(f.code == "OUTSIDE_WINDOW" for f in report.findings)

    @pytest.mark.asyncio
    async def test_type_mismatch_warning(self):
        verifier = DocumentVerifier()
        upload = make_upload(expected_type=DocumentType.TAX_RETURN)
        extraction = make_extraction(detected_type=DocumentType.PAY_STUB, overall_confidence=0.9)
        report = await verifier.verify(upload, extraction)
        assert any(f.code == "TYPE_MISMATCH" for f in report.findings)

    @pytest.mark.asyncio
    async def test_duplicate_detection(self):
        registry = InMemoryDuplicateRegistry()
        await registry.record("c_1", "abc" * 21 + "a", "doc_first")
        verifier = DocumentVerifier(duplicate_registry=registry)
        upload = make_upload(citizen_id="c_1", document_id="doc_second", sha="abc" * 21 + "a")
        extraction = make_extraction(overall_confidence=0.9)
        report = await verifier.verify(upload, extraction)
        assert any(f.code == "DUPLICATE" for f in report.findings)


# ─── Contradiction Detector ──────────────────────────────────────────────────

class TestContradictionDetector:
    def test_income_contradiction_blocking(self, jane):
        detector = ContradictionDetector()
        tax = make_extraction(
            detected_type=DocumentType.TAX_RETURN,
            extracted_kwargs={"adjusted_gross_income": 44000.0},
        )
        contradictions = detector.detect(jane, [tax])
        assert len(contradictions) >= 1
        income_c = next(c for c in contradictions if c.field == "annual_income")
        assert income_c.severity == "blocking"
        assert income_c.delta_pct > 0.20

    def test_name_match_no_contradiction(self, jane):
        detector = ContradictionDetector()
        license = make_extraction(
            detected_type=DocumentType.DRIVERS_LICENSE,
            extracted_kwargs={"first_name": "Jane", "last_name": "Doe"},
        )
        contradictions = detector.detect(jane, [license])
        assert not any(c.field in ("first_name", "last_name") for c in contradictions)

    def test_name_mismatch_warning(self, jane):
        detector = ContradictionDetector()
        license = make_extraction(
            detected_type=DocumentType.DRIVERS_LICENSE,
            extracted_kwargs={"first_name": "Janet", "last_name": "Smith"},
        )
        contradictions = detector.detect(jane, [license])
        assert any(c.field == "last_name" for c in contradictions)

    def test_within_tolerance_no_contradiction(self, jane):
        detector = ContradictionDetector()
        tax = make_extraction(
            detected_type=DocumentType.TAX_RETURN,
            extracted_kwargs={"adjusted_gross_income": 28500.0},
        )
        contradictions = detector.detect(jane, [tax])
        assert not any(c.field == "annual_income" for c in contradictions)


# ─── Form Filler ─────────────────────────────────────────────────────────────

class TestFormFiller:
    def test_fills_from_profile(self, jane):
        filler = FormFiller()
        template = get_form_template("SNAP")
        filled, report = filler.fill(
            sections=template, citizen_profile=jane,
            program_code="SNAP", benefit_id="b_snap",
        )
        first_name_field = next(
            f for s in filled.sections for f in s.fields if f.field_id == "first_name"
        )
        assert first_name_field.value == "Jane"
        assert first_name_field.source == "profile"

    def test_never_autofills_ssn(self, jane):
        filler = FormFiller()
        template = get_form_template("SNAP")
        filled, report = filler.fill(
            sections=template, citizen_profile=jane,
            program_code="SNAP", benefit_id="b_snap",
        )
        ssn_field = next(
            f for s in filled.sections for f in s.fields if f.field_id == "ssn"
        )
        assert ssn_field.value is None
        assert ssn_field.source == "blank"
        assert ssn_field.needs_review is True
        assert "ssn" in report.sensitive_skipped_field_ids

    def test_never_autofills_signature(self, jane):
        filler = FormFiller()
        template = get_form_template("SNAP")
        filled, report = filler.fill(
            sections=template, citizen_profile=jane,
            program_code="SNAP", benefit_id="b_snap",
        )
        signature_field = next(
            (f for s in filled.sections for f in s.fields if f.field_id == "signature"),
            None,
        )
        assert signature_field is not None
        assert signature_field.value is None
        assert signature_field.needs_review is True

    def test_fills_from_document(self, jane):
        filler = FormFiller()
        template = get_form_template("SNAP")
        paystub = make_extraction(
            detected_type=DocumentType.PAY_STUB,
            extracted_kwargs={"employer_name": "Acme Corp"},
            field_metadata={"employer_name": FieldExtraction(
                field_name="employer_name", value="Acme Corp", confidence=0.95,
            )},
        )
        filled, _ = filler.fill(
            sections=template, citizen_profile=FakeProfile(),
            extractions=[paystub],
            program_code="SNAP", benefit_id="b_snap",
        )
        employer_field = next(
            (f for s in filled.sections for f in s.fields if f.field_id == "employer_name"),
            None,
        )
        assert employer_field is not None
        assert employer_field.value == "Acme Corp"
        assert "document" in (employer_field.source or "")

    def test_low_confidence_flagged_for_review(self, jane):
        filler = FormFiller(confidence_review_threshold=0.85)
        template = get_form_template("SNAP")
        low_conf_profile = FakeProfile(
            first_name="Jane", field_confidences={"first_name": 0.60},
        )
        filled, _ = filler.fill(
            sections=template, citizen_profile=low_conf_profile,
            program_code="SNAP", benefit_id="b_snap",
        )
        first_name_field = next(
            f for s in filled.sections for f in s.fields if f.field_id == "first_name"
        )
        assert first_name_field.needs_review is True


# ─── Checklist Generator ─────────────────────────────────────────────────────

class TestChecklistGenerator:
    def test_all_pending_when_nothing_uploaded(self):
        gen = ChecklistGenerator()
        checklist = gen.generate(
            program_code="SNAP", benefit_id="b_snap", program_name="SNAP",
            required_document_types=["government_id", "proof_of_income", "utility_bill"],
        )
        assert checklist.total_items == 3
        assert checklist.verified_items == 0
        assert checklist.blocking_items_remaining == 3
        assert checklist.ready_to_submit is False

    def test_verified_when_uploaded_and_clean(self):
        gen = ChecklistGenerator()
        extraction = make_extraction(detected_type=DocumentType.DRIVERS_LICENSE)
        from src.application.schemas.documents import DocumentVerificationReport
        verification = DocumentVerificationReport(
            document_id=extraction.document_id, extraction_id=extraction.extraction_id,
            status=DocumentStatus.VERIFIED, quality_score=0.95, is_acceptable=True,
        )
        checklist = gen.generate(
            program_code="SNAP", benefit_id="b_snap", program_name="SNAP",
            required_document_types=["drivers_license"],
            uploaded_documents=[extraction],
            verification_reports=[verification],
        )
        assert checklist.verified_items == 1
        assert checklist.ready_to_submit is True

    def test_next_actions_prioritize_blocking(self):
        gen = ChecklistGenerator()
        checklist = gen.generate(
            program_code="SNAP", benefit_id="b_snap", program_name="SNAP",
            required_document_types=["government_id", "proof_of_income", "utility_bill"],
        )
        # First action should be uploading something blocking
        assert checklist.next_actions[0].blocking is True
        assert "Upload" in checklist.next_actions[0].title


# ─── Timeline Engine ─────────────────────────────────────────────────────────

class TestTimelineEngine:
    def test_initial_timeline_has_steps(self):
        engine = TimelineEngine()
        timeline = engine.initialize(benefit_id="b_snap", program_code="SNAP")
        assert timeline.current_stage == TimelineStage.ELIGIBILITY_CONFIRMED
        assert len(timeline.steps) >= 5
        assert timeline.progress_pct == 10

    def test_transition_to_submitted_sets_decision_estimate(self):
        engine = TimelineEngine()
        timeline = engine.initialize(benefit_id="b_snap", program_code="SNAP")
        timeline = engine.transition(timeline, TimelineStage.SUBMITTED, actor="citizen")
        assert timeline.actual_submission_at is not None
        assert timeline.estimated_decision_at is not None
        # SNAP processing is 30 days
        assert (timeline.estimated_decision_at - timeline.actual_submission_at).days == 30

    def test_approved_triggers_renewal_reminders(self):
        engine = TimelineEngine()
        timeline = engine.initialize(benefit_id="b_snap", program_code="SNAP")
        timeline = engine.transition(timeline, TimelineStage.APPROVED, actor="case_worker")
        assert timeline.next_renewal_date is not None
        assert len(timeline.renewal_reminders) >= 1

    def test_progress_pct_increases(self):
        engine = TimelineEngine()
        timeline = engine.initialize(benefit_id="b_snap", program_code="SNAP")
        start_pct = timeline.progress_pct
        timeline = engine.transition(timeline, TimelineStage.DOCUMENTS_GATHERING)
        timeline = engine.transition(timeline, TimelineStage.SUBMITTED)
        assert timeline.progress_pct > start_pct


# ─── AI Coach ────────────────────────────────────────────────────────────────

class TestAICoach:
    def test_generates_upload_tips_when_pending(self):
        from src.application.schemas.checklist import ApplicationChecklist, ChecklistItem
        coach = AICoach()
        checklist = ApplicationChecklist(
            checklist_id="ch1", benefit_id="b_snap", program_code="SNAP",
            items=[
                ChecklistItem(item_id="i1", document_type="government_id",
                              label="Gov ID", status=ChecklistItemStatus.PENDING,
                              examples=["Driver's License"], blocking=True),
            ],
            total_items=1, verified_items=0, pending_items=1, blocking_items_remaining=1,
            completion_pct=0.0,
        )
        advice = coach.coach(
            program_code="SNAP", benefit_id="b_snap", checklist=checklist,
        )
        assert len(advice.what_to_upload_next) >= 1
        assert advice.what_to_upload_next[0].category == "upload"

    def test_generates_fix_tips_on_contradictions(self):
        from src.application.schemas.checklist import ApplicationChecklist
        coach = AICoach()
        checklist = ApplicationChecklist(
            checklist_id="ch1", benefit_id="b_snap", program_code="SNAP",
            items=[], total_items=0, completion_pct=100.0, ready_to_submit=True,
        )
        contradictions = [
            Contradiction(
                field="annual_income", citizen_provided=28000, document_says=44000,
                document_id="d1", document_type=DocumentType.TAX_RETURN,
                severity="blocking", delta_pct=0.36, impact_on_eligibility="high",
                description="Income discrepancy", suggested_resolution="Confirm",
            ),
        ]
        advice = coach.coach(
            program_code="SNAP", benefit_id="b_snap",
            checklist=checklist, contradictions=contradictions,
        )
        assert len(advice.what_to_fix) >= 1
        assert any("income" in t.title.lower() for t in advice.what_to_fix)

    def test_common_mistakes_for_known_program(self):
        from src.application.schemas.checklist import ApplicationChecklist
        coach = AICoach()
        checklist = ApplicationChecklist(
            checklist_id="ch1", benefit_id="b_snap", program_code="SNAP",
            items=[], total_items=0, completion_pct=0.0,
        )
        advice = coach.coach(program_code="SNAP", benefit_id="b_snap", checklist=checklist)
        assert len(advice.common_mistakes_to_avoid) >= 1

    def test_encouragement_scales_with_progress(self):
        from src.application.schemas.checklist import ApplicationChecklist
        coach = AICoach()
        almost_done = ApplicationChecklist(
            checklist_id="ch1", benefit_id="b_snap", program_code="SNAP",
            items=[], total_items=4, verified_items=3, completion_pct=75.0,
        )
        advice = coach.coach(program_code="SNAP", benefit_id="b_snap", checklist=almost_done)
        assert advice.encouragement is not None
        assert "%" in advice.encouragement


# ─── End-to-end Copilot ──────────────────────────────────────────────────────

class TestApplicationCopilot:
    @pytest.mark.asyncio
    async def test_process_document_rejects_bad_file(self):
        copilot = ApplicationCopilot()
        upload = make_upload(file_size=10, mime="image/jpeg")
        result = await copilot.process_document(upload=upload, file_bytes=b"x" * 10)
        assert result.accepted is False
        assert len(result.quality_issues) >= 1

    @pytest.mark.asyncio
    async def test_process_document_full_pipeline(self):
        # Mock OCR
        mock_ocr = AsyncMock()
        mock_ocr.process.return_value = make_extraction(
            detected_type=DocumentType.PAY_STUB,
            extracted_kwargs={
                "first_name": "Jane", "income_gross": 1500.0, "income_period": "monthly",
                "issue_date": date.today() - timedelta(days=5),
            },
            field_metadata={
                "first_name": FieldExtraction(field_name="first_name", value="Jane", confidence=0.95),
                "income_gross": FieldExtraction(field_name="income_gross", value=1500.0, confidence=0.93),
            },
        )
        copilot = ApplicationCopilot(ocr=mock_ocr)
        upload = make_upload(file_size=100_000, expected_type=DocumentType.PAY_STUB)
        # Valid JPEG header
        result = await copilot.process_document(
            upload=upload, file_bytes=b"\xff\xd8\xff\xe0" + b"\x00" * 100_000,
        )
        assert result.extraction is not None
        assert result.verification is not None
        assert result.accepted is True

    def test_build_state_assembles_everything(self, jane):
        copilot = ApplicationCopilot()
        result = copilot.build_state(
            citizen_profile=jane,
            program_code="SNAP", benefit_id="b_snap", program_name="SNAP",
            required_document_types=["government_id", "proof_of_income", "utility_bill"],
        )
        assert result.checklist is not None
        assert result.filled_form is not None
        assert result.timeline is not None
        assert result.coach_advice is not None

    def test_build_state_advances_timeline_when_docs_verified(self, jane):
        from src.application.schemas.documents import DocumentVerificationReport
        copilot = ApplicationCopilot()
        license_extraction = make_extraction(
            document_id="d1", detected_type=DocumentType.DRIVERS_LICENSE,
            extracted_kwargs={"first_name": "Jane", "last_name": "Doe"},
        )
        verification = DocumentVerificationReport(
            document_id="d1", extraction_id=license_extraction.extraction_id,
            status=DocumentStatus.VERIFIED, quality_score=0.95, is_acceptable=True,
        )
        result = copilot.build_state(
            citizen_profile=jane,
            program_code="SNAP", benefit_id="b_snap", program_name="SNAP",
            required_document_types=["government_id"],
            extractions=[license_extraction], verifications=[verification],
        )
        assert result.checklist.ready_to_submit is True
        assert result.timeline.current_stage in (
            TimelineStage.READY_TO_SUBMIT, TimelineStage.APPLICATION_STARTED,
        )

    def test_contradictions_surface_in_result(self, jane):
        copilot = ApplicationCopilot()
        tax = make_extraction(
            document_id="d_tax", detected_type=DocumentType.TAX_RETURN,
            extracted_kwargs={"adjusted_gross_income": 50000.0},
        )
        result = copilot.build_state(
            citizen_profile=jane,
            program_code="SNAP", benefit_id="b_snap", program_name="SNAP",
            required_document_types=["proof_of_income"],
            extractions=[tax],
        )
        assert any(c.field == "annual_income" for c in result.contradictions)


# ─── Blacklist correctness ───────────────────────────────────────────────────

def test_blacklist_includes_critical_items():
    must_block = {"ssn", "signature", "pin", "password",
                  "bank_account_number", "credit_card", "cvv"}
    assert must_block.issubset(AUTOFILL_BLACKLIST)
