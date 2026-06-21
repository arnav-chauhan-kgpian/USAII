"""
Field Extractor — pulls structured fields from OCR text via GPT-4.1.

Uses Pydantic structured output. Every field has per-field confidence and
verbatim source text for audit.
"""
from __future__ import annotations

import logging
from openai import AsyncOpenAI

from ..schemas.documents import ExtractedFields, DocumentType
from .prompts import FIELD_EXTRACTION_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class FieldExtractor:
    """Structured field extraction from OCR text."""

    def __init__(
        self,
        client: AsyncOpenAI | None = None,
        model: str = "gpt-4.1",
        temperature: float = 0.0,
    ):
        self.client = client or AsyncOpenAI()
        self.model = model
        self.temperature = temperature

    async def extract(
        self,
        *,
        ocr_text: str,
        document_type: DocumentType,
    ) -> tuple[ExtractedFields, list[str]]:
        """
        Extract fields from OCR text. Returns (ExtractedFields, failure_messages).
        Never raises — failures captured in messages.
        """
        if not ocr_text or not ocr_text.strip():
            return ExtractedFields(), ["empty_ocr_text"]

        try:
            response = await self.client.beta.chat.completions.parse(
                model=self.model,
                temperature=self.temperature,
                messages=[
                    {"role": "system", "content": FIELD_EXTRACTION_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": (
                            f"# Document type\n{document_type.value}\n\n"
                            f"# OCR text\n{ocr_text[:12_000]}\n\n"
                            f"Extract fields per the schema. Leave unknown fields null."
                        ),
                    },
                ],
                response_format=ExtractedFields,
            )
            parsed = response.choices[0].message.parsed
            if parsed is None:
                return ExtractedFields(), ["parse_failed"]
            return parsed, []
        except Exception as e:
            logger.exception("field_extractor.failed")
            return ExtractedFields(), [f"extraction_error: {e}"]
