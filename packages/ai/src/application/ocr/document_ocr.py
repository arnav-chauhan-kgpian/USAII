"""
DocumentOCR — top-level orchestrator for the OCR pipeline.

Pipeline:
    image_bytes
        ↓
    [1] extract_text()         — full OCR pass via GPT-4.1 Vision
        ↓
    [2] classify_document()    — DocumentClassifier
        ↓
    [3] extract_fields()       — FieldExtractor (per-doc-type)
        ↓
    [4] detect_language()      — typically en, but flagged otherwise
        ↓
    [5] confidence_score()     — overall extraction quality score
        ↓
    ExtractionResult
"""
from __future__ import annotations

import asyncio
import base64
import logging
import re
import time
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from ..schemas.documents import (
    DocumentType, DocumentClassification, ExtractedFields, ExtractionResult,
)
from .classifier import DocumentClassifier
from .field_extractor import FieldExtractor
from .prompts import OCR_TEXT_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class _OCRTextOutput(BaseModel):
    text: str = Field(..., description="Full transcribed text, preserving layout where possible")
    detected_language: str = Field("en", description="ISO 639-1 language code")
    page_count: int = Field(1, ge=1)
    overall_confidence: float = Field(..., ge=0.0, le=1.0)
    failure_messages: list[str] = Field(default_factory=list)


class DocumentOCR:
    """
    Production OCR pipeline using GPT-4.1 Vision.

    Methods:
        extract_text(image_bytes)        → str (full OCR text)
        classify_document(image_bytes)   → DocumentClassification
        extract_fields(text, doc_type)   → ExtractedFields
        detect_language(text)            → ISO 639-1 code
        confidence_score(result)         → float in [0, 1]
        process(image_bytes, doc_id)     → ExtractionResult (full pipeline)
    """

    def __init__(
        self,
        client: AsyncOpenAI | None = None,
        model: str = "gpt-4.1",
        classifier: DocumentClassifier | None = None,
        field_extractor: FieldExtractor | None = None,
    ):
        self.client = client or AsyncOpenAI()
        self.model = model
        self.classifier = classifier or DocumentClassifier(client=self.client, model=model)
        self.field_extractor = field_extractor or FieldExtractor(client=self.client, model=model)

    # ─── Atomic operations ───────────────────────────────────────────────────

    async def extract_text(
        self,
        image_bytes: bytes,
        *,
        mime_type: str = "image/jpeg",
    ) -> _OCRTextOutput:
        """OCR a document image. Returns text + language + confidence."""
        b64 = base64.b64encode(image_bytes).decode("ascii")
        data_url = f"data:{mime_type};base64,{b64}"

        try:
            response = await self.client.beta.chat.completions.parse(
                model=self.model,
                temperature=0.0,
                messages=[
                    {"role": "system", "content": OCR_TEXT_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Transcribe all text from this document."},
                            {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
                        ],
                    },
                ],
                response_format=_OCRTextOutput,
            )
            parsed = response.choices[0].message.parsed
            if parsed is None:
                return _OCRTextOutput(
                    text="", detected_language="unknown",
                    overall_confidence=0.0, failure_messages=["ocr_parse_failed"],
                )
            return parsed
        except Exception as e:
            logger.exception("ocr.extract_text.failed")
            return _OCRTextOutput(
                text="", detected_language="unknown",
                overall_confidence=0.0, failure_messages=[f"ocr_error: {e}"],
            )

    async def classify_document(
        self,
        image_bytes: bytes,
        *,
        mime_type: str = "image/jpeg",
        expected_type: DocumentType | None = None,
    ) -> DocumentClassification:
        return await self.classifier.classify(
            image_bytes, mime_type=mime_type, expected_type=expected_type,
        )

    async def extract_fields(
        self,
        *,
        ocr_text: str,
        document_type: DocumentType,
    ) -> tuple[ExtractedFields, list[str]]:
        return await self.field_extractor.extract(
            ocr_text=ocr_text, document_type=document_type,
        )

    @staticmethod
    def detect_language(text: str) -> str:
        """
        Lightweight language detection from OCR text.

        Production-grade approach would use langdetect; we use a simple heuristic
        based on common-word frequency that's good enough as a sanity check.
        """
        if not text:
            return "unknown"
        sample = text.lower()[:2000]
        markers = {
            "en": [" the ", " and ", " of ", " to ", " is ", " for "],
            "es": [" el ", " la ", " de ", " y ", " que ", " en "],
            "fr": [" le ", " la ", " et ", " de ", " que ", " est "],
            "zh": ["一", "二", "三"],
            "ar": ["ال"],
        }
        scores = {
            lang: sum(sample.count(m) for m in markers_list)
            for lang, markers_list in markers.items()
        }
        best = max(scores.items(), key=lambda x: x[1])
        return best[0] if best[1] > 0 else "unknown"

    @staticmethod
    def confidence_score(
        ocr_confidence: float,
        classification_confidence: float,
        extracted: ExtractedFields,
    ) -> float:
        """
        Combine signals into an overall extraction quality score.

        Weighted:
        - OCR confidence: 0.35
        - Classification confidence: 0.25
        - Mean per-field confidence on extracted fields: 0.40
        """
        if extracted.field_metadata:
            field_conf = sum(m.confidence for m in extracted.field_metadata.values()) / len(extracted.field_metadata)
        else:
            field_conf = ocr_confidence * 0.8  # fallback when no field metadata

        return round(
            0.35 * ocr_confidence + 0.25 * classification_confidence + 0.40 * field_conf,
            4,
        )

    # ─── Full pipeline ───────────────────────────────────────────────────────

    async def process(
        self,
        image_bytes: bytes,
        *,
        document_id: str,
        mime_type: str = "image/jpeg",
        expected_type: DocumentType | None = None,
    ) -> ExtractionResult:
        """Run the full OCR → classify → extract → score pipeline."""
        start = time.monotonic()

        # Run OCR and classification in parallel
        ocr_task = asyncio.create_task(self.extract_text(image_bytes, mime_type=mime_type))
        classify_task = asyncio.create_task(
            self.classify_document(image_bytes, mime_type=mime_type, expected_type=expected_type)
        )
        ocr_output, classification = await asyncio.gather(ocr_task, classify_task)

        # Field extraction depends on classification
        if classification.detected_type == DocumentType.UNKNOWN:
            extracted, extract_failures = ExtractedFields(), ["document_type_unknown_no_extraction"]
        else:
            extracted, extract_failures = await self.extract_fields(
                ocr_text=ocr_output.text, document_type=classification.detected_type,
            )

        # Heuristic language confirmation
        heuristic_lang = self.detect_language(ocr_output.text)
        final_lang = ocr_output.detected_language if ocr_output.detected_language != "unknown" else heuristic_lang

        overall_conf = self.confidence_score(
            ocr_confidence=ocr_output.overall_confidence,
            classification_confidence=classification.confidence,
            extracted=extracted,
        )

        all_failures = list(ocr_output.failure_messages) + list(extract_failures)

        return ExtractionResult(
            document_id=document_id,
            classification=classification,
            extracted=extracted,
            raw_text=ocr_output.text,
            detected_language=final_lang,
            overall_confidence=overall_conf,
            pages_detected=ocr_output.page_count,
            has_failures=len(all_failures) > 0,
            failure_messages=all_failures,
            ocr_model=self.model,
            extraction_duration_ms=int((time.monotonic() - start) * 1000),
        )
