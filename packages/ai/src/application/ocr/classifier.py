"""
Document classifier — uses GPT-4.1 Vision to identify document type from image.

Stateless. Returns DocumentClassification with confidence and alternatives.
"""
from __future__ import annotations

import base64
import logging
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from ..schemas.documents import DocumentClassification, DocumentType
from .prompts import DOCUMENT_CLASSIFIER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class _ClassifierAlternative(BaseModel):
    document_type: DocumentType
    confidence: float = Field(..., ge=0.0, le=1.0)


class _ClassifierOutput(BaseModel):
    detected_type: DocumentType
    confidence: float = Field(..., ge=0.0, le=1.0)
    alternative_types: list[_ClassifierAlternative] = Field(default_factory=list, max_length=3)
    rationale: str


class DocumentClassifier:
    """Wraps GPT-4.1 Vision for document type classification."""

    def __init__(
        self,
        client: AsyncOpenAI | None = None,
        model: str = "gpt-4.1",
        temperature: float = 0.0,
    ):
        self.client = client or AsyncOpenAI()
        self.model = model
        self.temperature = temperature

    async def classify(
        self,
        image_bytes: bytes,
        *,
        mime_type: str = "image/jpeg",
        expected_type: DocumentType | None = None,
    ) -> DocumentClassification:
        """
        Classify a single document image.

        Args:
            image_bytes: raw image data.
            mime_type:   image/jpeg | image/png | image/webp | application/pdf
            expected_type: what the user said they were uploading (for matches_expected).

        Returns:
            DocumentClassification with type, confidence, alternatives, rationale.
        """
        b64 = base64.b64encode(image_bytes).decode("ascii")
        data_url = f"data:{mime_type};base64,{b64}"

        try:
            response = await self.client.beta.chat.completions.parse(
                model=self.model,
                temperature=self.temperature,
                messages=[
                    {"role": "system", "content": DOCUMENT_CLASSIFIER_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Classify this document. Be honest about confidence."},
                            {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
                        ],
                    },
                ],
                response_format=_ClassifierOutput,
            )
            parsed = response.choices[0].message.parsed
            if parsed is None:
                return self._unknown("classifier returned no structured output")

            matches_expected = (
                None if expected_type is None
                else parsed.detected_type == expected_type
            )

            return DocumentClassification(
                detected_type=parsed.detected_type,
                confidence=parsed.confidence,
                alternative_types=[(a.document_type, a.confidence) for a in parsed.alternative_types],
                rationale=parsed.rationale,
                matches_expected=matches_expected,
            )
        except Exception as e:
            logger.exception("classifier.failed")
            return self._unknown(f"error: {e}")

    @staticmethod
    def _unknown(rationale: str) -> DocumentClassification:
        return DocumentClassification(
            detected_type=DocumentType.UNKNOWN,
            confidence=0.0,
            alternative_types=[],
            rationale=rationale,
            matches_expected=None,
        )
