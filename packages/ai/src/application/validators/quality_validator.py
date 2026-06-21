"""
QualityValidator — pre-upload quality gates.

Runs cheap, deterministic checks on a file BEFORE we spend money on OCR:
- File size sanity (too small = blank, too large = wrong file)
- MIME type allowed
- Detected MIME matches claimed MIME
- Basic image format readability (for image uploads)

Returns a list of issues. Empty list = ready to OCR.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


ALLOWED_MIME_TYPES = {
    "image/jpeg", "image/jpg", "image/png", "image/webp", "image/heic",
    "application/pdf",
}

MIN_FILE_SIZE_BYTES = 5 * 1024          # 5 KB
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


class QualityIssue(BaseModel):
    severity: str = Field(..., description="info | warning | blocking")
    code: str
    description: str
    suggested_fix: str | None = None


class QualityValidator:
    """Deterministic pre-OCR validation."""

    def __init__(
        self,
        allowed_mime_types: set[str] = None,
        min_file_size: int = MIN_FILE_SIZE_BYTES,
        max_file_size: int = MAX_FILE_SIZE_BYTES,
    ):
        self.allowed_mime_types = allowed_mime_types or ALLOWED_MIME_TYPES
        self.min_file_size = min_file_size
        self.max_file_size = max_file_size

    def validate(
        self,
        *,
        file_size_bytes: int,
        mime_type: str,
        file_bytes: bytes | None = None,
    ) -> list[QualityIssue]:
        """Run all checks. Returns issues; empty list = OK."""
        issues: list[QualityIssue] = []

        # [1] Size
        if file_size_bytes < self.min_file_size:
            issues.append(QualityIssue(
                severity="blocking", code="FILE_TOO_SMALL",
                description=f"File is only {file_size_bytes} bytes — likely blank or corrupted.",
                suggested_fix="Try uploading again, making sure the file isn't empty.",
            ))
        elif file_size_bytes > self.max_file_size:
            issues.append(QualityIssue(
                severity="blocking", code="FILE_TOO_LARGE",
                description=f"File is {file_size_bytes/1024/1024:.1f} MB — limit is "
                            f"{self.max_file_size/1024/1024:.0f} MB.",
                suggested_fix="Reduce file size: take a new photo, or use a PDF compressor.",
            ))

        # [2] MIME type allowed
        mime = mime_type.lower()
        if mime not in self.allowed_mime_types:
            issues.append(QualityIssue(
                severity="blocking", code="UNSUPPORTED_TYPE",
                description=f"File type '{mime_type}' is not supported.",
                suggested_fix="Please upload as PDF, JPG, PNG, or WebP.",
            ))

        # [3] Magic-byte detection (basic, no external libs)
        if file_bytes is not None and len(file_bytes) >= 8:
            detected = self._sniff_mime(file_bytes)
            if detected is not None and detected != mime:
                if not (mime.startswith("image/") and detected.startswith("image/")):
                    issues.append(QualityIssue(
                        severity="warning", code="MIME_MISMATCH",
                        description=f"File claims to be '{mime}' but content looks like '{detected}'.",
                        suggested_fix="Re-upload to make sure the file is what you intend.",
                    ))

        return issues

    @staticmethod
    def _sniff_mime(file_bytes: bytes) -> str | None:
        """Quick magic-byte detection. Returns None if uncertain."""
        if file_bytes.startswith(b"\xff\xd8\xff"):     return "image/jpeg"
        if file_bytes.startswith(b"\x89PNG\r\n\x1a\n"): return "image/png"
        if file_bytes.startswith(b"RIFF") and b"WEBP" in file_bytes[:16]: return "image/webp"
        if file_bytes.startswith(b"%PDF-"):             return "application/pdf"
        return None
