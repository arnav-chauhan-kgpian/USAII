"""Human-review routes — the escalation queue and decisions."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db import Escalation, User, get_session
from deps import require_role

router = APIRouter()


class ReviewDecision(BaseModel):
    decision: str  # "approved" | "denied" | "needs_info"
    notes: str = ""
    reviewer: str = "case_worker"


def _serialize(e: Escalation) -> dict:
    return {
        "id": e.id,
        "citizen_id": e.citizen_id,
        "program_code": e.program_code,
        "tier": e.tier,
        "priority": e.priority,
        "sla_hours": e.sla_hours,
        "rationale": e.rationale,
        "status": e.status,
        "created_at": e.created_at.isoformat() if e.created_at else None,
    }


@router.get("/queue")
async def review_queue(
    status: str = "open",
    session: AsyncSession = Depends(get_session),
    _user: User = Depends(require_role("caseworker", "admin")),
) -> dict:
    rows = (
        await session.scalars(
            select(Escalation)
            .where(Escalation.status == status)
            .order_by(Escalation.created_at.desc())
        )
    ).all()
    return {"count": len(rows), "queue": [_serialize(e) for e in rows]}


@router.post("/{escalation_id}/decide")
async def decide(
    escalation_id: str,
    body: ReviewDecision,
    session: AsyncSession = Depends(get_session),
    _user: User = Depends(require_role("caseworker", "admin")),
) -> dict:
    e = await session.get(Escalation, escalation_id)
    if not e:
        raise HTTPException(404, "Escalation not found")
    e.status = body.decision
    payload = dict(e.payload or {})
    payload["review"] = body.model_dump()
    e.payload = payload
    await session.commit()
    return _serialize(e)
