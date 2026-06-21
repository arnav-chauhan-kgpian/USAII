"""
Sentinel — Background worker (arq + Redis).

Runs LangGraph orchestration, OCR, and LLM narration off the request path so the
API stays responsive. Tasks enqueue from the API via arq; results persist to
Postgres. The deterministic eligibility engine is reused unchanged from
packages/ai through the API's engine_service.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Make the API src + AI engine importable (mirrors apps/api/src/bootstrap.py)
_REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO_ROOT / "apps" / "api" / "src"))
sys.path.insert(0, str(_REPO_ROOT / "packages" / "ai" / "src"))

import bootstrap  # noqa: E402,F401  (AI engine path)
import engine_service as es  # noqa: E402

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")


async def evaluate_all_task(ctx: dict, profile: dict, citizen_id: str | None = None) -> dict:
    """Background full-eligibility evaluation (all programs)."""
    results = await es.evaluate_all(profile=profile, citizen_id=citizen_id)
    return {
        "citizen_id": citizen_id,
        "programs": [
            {
                "program_code": prog["code"],
                "verdict": str(getattr(r.verdict, "value", r.verdict)),
                "confidence": r.confidence,
            }
            for prog, r in results
        ],
    }


async def ocr_document_task(ctx: dict, document_id: str, image_b64: str, mime_type: str) -> dict:
    """Background OCR + field extraction (requires LLM provider key)."""
    import base64

    from application.ocr.document_ocr import DocumentOCR  # type: ignore

    ocr = DocumentOCR()
    result = await ocr.process(
        base64.b64decode(image_b64), document_id=document_id, mime_type=mime_type
    )
    return {"document_id": document_id, "confidence": result.overall_confidence}


async def startup(ctx: dict) -> None:
    print("[sentinel-worker] started", flush=True)


async def shutdown(ctx: dict) -> None:
    print("[sentinel-worker] stopped", flush=True)


class WorkerSettings:
    """arq worker configuration. Run: `arq worker.WorkerSettings`."""

    functions = [evaluate_all_task, ocr_document_task]
    on_startup = startup
    on_shutdown = shutdown

    @staticmethod
    def redis_settings():
        from arq.connections import RedisSettings

        return RedisSettings.from_dsn(REDIS_URL)
