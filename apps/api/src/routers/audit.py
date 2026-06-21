"""Audit routes — retrieve records and verify tamper-evident integrity.

All routes require authentication. List/summary responses omit the PII profile
snapshot; the full payload is only returned to caseworker/admin roles on the
single-record endpoint.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db import AuditRecord, User, get_session
from deps import canonical_checksum, get_current_user, require_role

router = APIRouter()


def _summary(rec: AuditRecord) -> dict:
    """PII-free summary (safe for lists)."""
    return {
        "id": rec.id,
        "citizen_id": rec.citizen_id,
        "program_code": rec.program_code,
        "verdict": rec.verdict,
        "confidence": rec.confidence,
        "checksum": rec.checksum,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
    }


@router.get("")
async def list_audit(
    citizen_id: str | None = None,
    limit: int = 50,
    session: AsyncSession = Depends(get_session),
    _user: User = Depends(get_current_user),
) -> dict:
    stmt = select(AuditRecord).order_by(AuditRecord.created_at.desc()).limit(min(limit, 200))
    if citizen_id:
        stmt = stmt.where(AuditRecord.citizen_id == citizen_id)
    rows = (await session.scalars(stmt)).all()
    return {"count": len(rows), "records": [_summary(r) for r in rows]}


@router.get("/{audit_id}")
async def get_audit(
    audit_id: str,
    session: AsyncSession = Depends(get_session),
    _user: User = Depends(require_role("caseworker", "admin")),
) -> dict:
    """Full record incl. payload — caseworker/admin only."""
    rec = await session.get(AuditRecord, audit_id)
    if not rec:
        raise HTTPException(404, "Audit record not found")
    return {**_summary(rec), "payload": rec.payload}


@router.get("/{audit_id}/verify")
async def verify_audit(
    audit_id: str,
    session: AsyncSession = Depends(get_session),
    _user: User = Depends(get_current_user),
) -> dict:
    rec = await session.get(AuditRecord, audit_id)
    if not rec:
        raise HTTPException(404, "Audit record not found")
    recomputed = canonical_checksum(rec.payload)
    return {
        "audit_id": audit_id,
        "stored_checksum": rec.checksum,
        "recomputed_checksum": recomputed,
        "integrity_ok": recomputed == rec.checksum,
    }
