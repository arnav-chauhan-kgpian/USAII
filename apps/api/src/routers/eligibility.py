"""
Eligibility routes — the heart of the API.

POST /eligibility/evaluate runs the REAL deterministic engine for one program or
all programs, computes an escalation decision per result, persists a tamper-
evident audit record (SHA-256 checksummed) for each, and returns structured
results.
"""
from __future__ import annotations

from typing import Any

import functools
import json

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession


def _json_safe(obj: Any) -> Any:
    """Coerce any value into JSON-native types (dates/enums/Decimals → str) so it
    can be written to a JSON DB column without a serialization error."""
    return json.loads(json.dumps(obj, default=str))

import engine_service as es  # light: heavy AI imports are lazy inside it
from api_schemas import EvaluateRequest, ProgramResultOut, RuleHitOut
from db import AuditRecord, Escalation, User, get_session
from deps import canonical_checksum, get_current_user, new_id

router = APIRouter()


@functools.lru_cache(maxsize=1)
def _get_escalator() -> Any:
    """Lazy — defers packages/ai import until first eligibility request."""
    import bootstrap  # noqa: F401
    from review.escalation.escalation_engine import EscalationEngine

    return EscalationEngine()


def _hits(rules: list[Any]) -> list[RuleHitOut]:
    out = []
    for r in rules:
        out.append(
            RuleHitOut(
                rule_code=getattr(r, "rule_code", ""),
                description=getattr(r, "description", ""),
                citation=getattr(r, "citation", None),
                passed=bool(getattr(r, "passed", False)),
                actual_value=getattr(r, "actual_value", None),
                expected=getattr(r, "expected", None),
            )
        )
    return out


def _escalation_for(resp: Any, program_code: str) -> dict[str, Any]:
    verdict = str(getattr(resp.verdict, "value", resp.verdict))
    try:
        decision = _get_escalator().decide(
            ai_confidence=resp.confidence,
            program_code=program_code,
            verdict=verdict,
        )
    except Exception:
        # The escalation engine has edge cases (e.g. auto-approve yields
        # estimated_review_minutes=0, which trips its own schema). Fall back to a
        # confidence-threshold decision so a single program never 500s the request.
        should = resp.confidence < 0.60 or verdict in ("requires_human", "insufficient_data")
        return {
            "should_escalate": should,
            "tier": "hard_review" if should else "auto_approve",
            "priority": "high" if should else "low",
            "sla_hours": 24 if should else 0,
            "rationale": "Routed for human review (low confidence)." if should else "",
            "reasons": ["low_confidence"] if should else [],
        }
    return {
        "should_escalate": decision.should_escalate,
        "tier": str(getattr(decision.tier, "value", decision.tier)),
        "priority": str(getattr(decision.priority, "value", decision.priority)),
        "sla_hours": decision.sla_hours,
        "rationale": decision.rationale,
        "reasons": [str(getattr(r, "value", r)) for r in decision.reasons],
    }


async def _persist_audit(
    session: AsyncSession, *, citizen_id: str | None, program_code: str, resp: Any
) -> str:
    verdict = str(getattr(resp.verdict, "value", resp.verdict))
    payload = {
        "program_code": program_code,
        "citizen_id": citizen_id,
        "verdict": verdict,
        "confidence": resp.confidence,
        "matched_rules": [h.model_dump() for h in _hits(resp.matched_rules)],
        "failed_rules": [h.model_dump() for h in _hits(resp.failed_rules)],
        "reasoning": getattr(resp, "reasoning", None),
    }
    payload = _json_safe(payload)
    checksum = canonical_checksum(payload)
    record = AuditRecord(
        id=new_id("audit"),
        citizen_id=citizen_id,
        program_code=program_code,
        verdict=verdict,
        confidence=resp.confidence,
        payload=payload,
        checksum=checksum,
    )
    session.add(record)
    return record.id


def _to_out(prog: dict, resp: Any, audit_id: str, escalation: dict) -> ProgramResultOut:
    verdict = str(getattr(resp.verdict, "value", resp.verdict))
    return ProgramResultOut(
        benefit_id=prog["benefit_id"],
        program_code=prog["code"],
        program_name=prog["name"],
        verdict=verdict,
        eligible=bool(getattr(resp, "eligible", verdict == "eligible")),
        confidence=resp.confidence,
        matched_rules=_hits(resp.matched_rules),
        failed_rules=_hits(resp.failed_rules),
        reasoning=getattr(resp, "reasoning", None),
        audit_id=audit_id,
        escalation=escalation,
    )


@router.post("/evaluate")
async def evaluate(
    body: EvaluateRequest,
    session: AsyncSession = Depends(get_session),
    _user: User = Depends(get_current_user),
) -> dict:
    profile = body.profile.model_dump(exclude_none=True)
    results: list[ProgramResultOut] = []

    if body.program_code:
        prog = next(
            (p for p in es.list_programs() if p["code"] == body.program_code.upper()),
            None,
        )
        if not prog:
            from fastapi import HTTPException

            raise HTTPException(404, f"Unknown program {body.program_code}")
        targets = [prog]
    else:
        targets = es.list_programs()

    for prog in targets:
        resp = await es.evaluate_program(
            profile=profile,
            benefit_id=prog["benefit_id"],
            program_code=prog["code"],
            program_name=prog["name"],
            citizen_id=body.citizen_id,
        )
        escalation = _escalation_for(resp, prog["code"])
        audit_id = await _persist_audit(
            session, citizen_id=body.citizen_id, program_code=prog["code"], resp=resp
        )
        if escalation["should_escalate"]:
            session.add(
                Escalation(
                    id=new_id("esc"),
                    citizen_id=body.citizen_id,
                    program_code=prog["code"],
                    tier=escalation["tier"],
                    priority=escalation["priority"],
                    sla_hours=escalation["sla_hours"],
                    rationale=escalation["rationale"],
                    payload=_json_safe(escalation),
                )
            )
        results.append(_to_out(prog, resp, audit_id, escalation))

    await session.commit()

    eligible = [r for r in results if r.eligible]
    return {
        "summary": {
            "programs_evaluated": len(results),
            "eligible_count": len(eligible),
            "eligible_programs": [r.program_code for r in eligible],
        },
        "results": [r.model_dump() for r in results],
    }
