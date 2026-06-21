"""ReviewAuditViewer — read-side companion for ReviewAuditWriter."""
from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field

from ..schemas.audit import ReviewAuditEvent, AuditDiffResult
from .audit_writer import ReviewAuditWriter, ReviewAuditBackend, InMemoryReviewAuditBackend


class CaseAuditView(BaseModel):
    """Case-worker-friendly rendering of a case's audit history."""
    case_id: str
    total_events: int
    timeline: list[dict[str, Any]]
    decisions: list[dict[str, Any]] = Field(default_factory=list)
    notifications_sent: int = 0
    sla_breaches: int = 0
    times_reassigned: int = 0
    integrity_verified_count: int = 0
    integrity_failed_count: int = 0


class ReviewAuditViewer:
    """Read-side queries over the review audit log."""

    def __init__(
        self,
        backend: ReviewAuditBackend | None = None,
        writer: ReviewAuditWriter | None = None,
    ):
        self.backend = backend or (writer.backend if writer else InMemoryReviewAuditBackend())
        self.writer = writer or ReviewAuditWriter(backend=self.backend)

    async def get_event(self, audit_id: str) -> ReviewAuditEvent | None:
        return await self.backend.get(audit_id)

    async def events_for_case(self, case_id: str, limit: int = 100) -> list[ReviewAuditEvent]:
        return await self.backend.list_for_case(case_id, limit)

    async def events_for_reviewer(self, reviewer_id: str, limit: int = 100) -> list[ReviewAuditEvent]:
        return await self.backend.list_for_reviewer(reviewer_id, limit)

    async def render_case_history(self, case_id: str) -> CaseAuditView:
        events = await self.backend.list_for_case(case_id, limit=500)
        timeline: list[dict[str, Any]] = []
        decisions: list[dict[str, Any]] = []
        notifications_sent = 0
        sla_breaches = 0
        reassignments = 0
        integrity_ok = 0
        integrity_failed = 0

        for e in events:
            ok = self.writer.verify_checksum(e)
            if ok: integrity_ok += 1
            else:  integrity_failed += 1

            timeline.append({
                "audit_id": e.audit_id,
                "event_type": e.event_type.value,
                "actor_id": e.actor_id,
                "actor_role": e.actor_role,
                "action": e.action,
                "reason": e.reason,
                "occurred_at": e.created_at.isoformat(),
                "integrity_verified": ok,
            })

            if e.event_type.value.startswith("decision."):
                decisions.append({
                    "audit_id": e.audit_id,
                    "action": e.action,
                    "reviewer_id": e.actor_id,
                    "notes": e.reason,
                    "agreed_with_ai": (e.payload or {}).get("agreed_with_ai"),
                    "at": e.created_at.isoformat(),
                })

            if e.event_type.value == "notification.sent":
                notifications_sent += 1
            if e.event_type.value == "sla.breached":
                sla_breaches += 1
            if e.event_type.value == "case.reassigned":
                reassignments += 1

        return CaseAuditView(
            case_id=case_id,
            total_events=len(events),
            timeline=timeline,
            decisions=decisions,
            notifications_sent=notifications_sent,
            sla_breaches=sla_breaches,
            times_reassigned=reassignments,
            integrity_verified_count=integrity_ok,
            integrity_failed_count=integrity_failed,
        )

    async def diff(self, earlier_audit_id: str, later_audit_id: str) -> AuditDiffResult | None:
        earlier = await self.backend.get(earlier_audit_id)
        later = await self.backend.get(later_audit_id)
        if earlier is None or later is None:
            return None
        if earlier.case_id != later.case_id:
            return None

        elapsed = int((later.created_at - earlier.created_at).total_seconds())
        before = earlier.after_state or {}
        after = later.after_state or {}
        fields_changed = sorted({
            k for k in (set(before.keys()) | set(after.keys()))
            if before.get(k) != after.get(k)
        })

        status_changed = before.get("status") != after.get("status") if "status" in fields_changed else False
        assignee_changed = before.get("assigned_to") != after.get("assigned_to") if "assigned_to" in fields_changed else False

        notes: list[str] = []
        if status_changed:
            notes.append(f"status: {before.get('status')} → {after.get('status')}")
        if assignee_changed:
            notes.append(f"reviewer: {before.get('assigned_to')} → {after.get('assigned_to')}")
        if elapsed > 0:
            notes.append(f"elapsed: {elapsed // 60} min")

        confidence_delta = None
        if (
            earlier.ai_confidence_at_action is not None
            and later.ai_confidence_at_action is not None
        ):
            confidence_delta = round(
                later.ai_confidence_at_action - earlier.ai_confidence_at_action, 4
            )

        return AuditDiffResult(
            earlier_audit_id=earlier_audit_id,
            later_audit_id=later_audit_id,
            case_id=earlier.case_id,
            status_changed=status_changed,
            assignee_changed=assignee_changed,
            confidence_delta=confidence_delta,
            fields_changed=fields_changed,
            notes=notes,
            elapsed_seconds=elapsed,
        )

    async def verify_integrity(self, audit_id: str) -> bool:
        event = await self.backend.get(audit_id)
        if event is None:
            return False
        return self.writer.verify_checksum(event)

    async def reviewer_stats(self, reviewer_id: str) -> dict[str, Any]:
        """Aggregate stats per reviewer — decisions count, agreement rate."""
        events = await self.backend.list_for_reviewer(reviewer_id, limit=10_000)
        decisions = [e for e in events if e.event_type.value.startswith("decision.")]
        agreed = sum(
            1 for e in decisions if (e.payload or {}).get("agreed_with_ai") is True
        )
        return {
            "reviewer_id": reviewer_id,
            "total_decisions": len(decisions),
            "approved": sum(1 for e in decisions if e.action == "approve"),
            "rejected": sum(1 for e in decisions if e.action == "reject"),
            "info_requested": sum(1 for e in decisions if e.action == "request_more_information"),
            "overrode_ai_count": sum(
                1 for e in decisions if (e.payload or {}).get("agreed_with_ai") is False
            ),
            "agreed_with_ai_count": agreed,
            "ai_agreement_rate": (
                round(agreed / len(decisions), 4) if decisions else None
            ),
        }
