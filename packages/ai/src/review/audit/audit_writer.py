"""
ReviewAuditWriter — immutable, checksum-protected audit log for the review system.

Every reviewer action, every state transition, every notification is recorded.
Records are append-only — backends reject UPDATE/DELETE.
"""
from __future__ import annotations

import hashlib
import json
import logging
from typing import Any, Protocol
from pydantic import BaseModel

from ..schemas.audit import ReviewAuditEvent, ReviewAuditEventType

logger = logging.getLogger(__name__)


# ─── Backend protocol ────────────────────────────────────────────────────────

class ReviewAuditBackend(Protocol):
    async def insert(self, event: ReviewAuditEvent) -> str: ...
    async def get(self, audit_id: str) -> ReviewAuditEvent | None: ...
    async def list_for_case(self, case_id: str, limit: int = 100) -> list[ReviewAuditEvent]: ...
    async def list_for_reviewer(self, reviewer_id: str, limit: int = 100) -> list[ReviewAuditEvent]: ...


# ─── In-memory backend ───────────────────────────────────────────────────────

class InMemoryReviewAuditBackend:
    def __init__(self):
        self._events: dict[str, ReviewAuditEvent] = {}

    async def insert(self, event: ReviewAuditEvent) -> str:
        if event.audit_id in self._events:
            raise ValueError(f"Audit event {event.audit_id} already exists — append-only")
        self._events[event.audit_id] = event
        return event.audit_id

    async def get(self, audit_id: str) -> ReviewAuditEvent | None:
        return self._events.get(audit_id)

    async def list_for_case(self, case_id: str, limit: int = 100) -> list[ReviewAuditEvent]:
        out = [e for e in self._events.values() if e.case_id == case_id]
        return sorted(out, key=lambda e: e.created_at)[:limit]

    async def list_for_reviewer(self, reviewer_id: str, limit: int = 100) -> list[ReviewAuditEvent]:
        out = [e for e in self._events.values() if e.actor_id == reviewer_id]
        return sorted(out, key=lambda e: e.created_at, reverse=True)[:limit]


# ─── The writer ──────────────────────────────────────────────────────────────

class ReviewAuditWriter:
    """Builds, checksums, and persists review audit events."""

    def __init__(
        self,
        backend: ReviewAuditBackend | None = None,
        engine_version: str = "1.0.0",
        review_version: str = "1.0.0",
    ):
        self.backend = backend or InMemoryReviewAuditBackend()
        self.engine_version = engine_version
        self.review_version = review_version

    async def record(
        self,
        *,
        event_type: ReviewAuditEventType,
        case_id: str,
        actor_id: str,
        actor_role: str = "system",
        citizen_id: str | None = None,
        action: str | None = None,
        reason: str | None = None,
        before_state: dict[str, Any] | None = None,
        after_state: dict[str, Any] | None = None,
        ai_confidence_at_action: float | None = None,
        payload: dict[str, Any] | None = None,
        request_id: str | None = None,
        correlation_id: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        is_sensitive: bool = False,
    ) -> ReviewAuditEvent:
        """Build, checksum, persist an audit event."""
        event = ReviewAuditEvent(
            event_type=event_type,
            case_id=case_id,
            citizen_id=citizen_id,
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            reason=reason,
            before_state=before_state,
            after_state=after_state,
            ai_confidence_at_action=ai_confidence_at_action,
            payload=payload or {},
            request_id=request_id,
            correlation_id=correlation_id,
            ip_address=ip_address,
            user_agent=user_agent,
            engine_version=self.engine_version,
            review_version=self.review_version,
            is_sensitive=is_sensitive,
        )
        event.checksum = self._compute_checksum(event)
        await self.backend.insert(event)
        logger.info(
            "review_audit.recorded",
            extra={
                "audit_id": event.audit_id,
                "event_type": event_type.value,
                "case_id": case_id, "actor_id": actor_id,
            },
        )
        return event

    # ─── Convenience helpers ─────────────────────────────────────────────────

    async def record_case_created(
        self, *, case_id: str, citizen_id: str | None,
        ai_confidence: float, tier: str, priority: str, reasons: list[str],
        correlation_id: str | None = None,
    ) -> ReviewAuditEvent:
        return await self.record(
            event_type=ReviewAuditEventType.CASE_CREATED,
            case_id=case_id, actor_id="ai_agent", actor_role="ai_agent",
            citizen_id=citizen_id,
            ai_confidence_at_action=ai_confidence,
            after_state={"tier": tier, "priority": priority, "reasons": reasons},
            payload={"escalation_reasons": reasons},
            correlation_id=correlation_id,
        )

    async def record_assignment(
        self, *, case_id: str, reviewer_id: str, prior_reviewer_id: str | None = None,
        rationale: str | None = None,
    ) -> ReviewAuditEvent:
        return await self.record(
            event_type=(
                ReviewAuditEventType.CASE_REASSIGNED if prior_reviewer_id
                else ReviewAuditEventType.CASE_ASSIGNED
            ),
            case_id=case_id, actor_id="system",
            before_state={"assigned_to": prior_reviewer_id},
            after_state={"assigned_to": reviewer_id},
            reason=rationale,
        )

    async def record_decision(
        self, *, case_id: str, reviewer_id: str, action: str,
        reviewer_notes: str, agreed_with_ai: bool,
        ai_confidence: float | None = None,
        info_requested: list[str] | None = None,
        ip_address: str | None = None, user_agent: str | None = None,
    ) -> ReviewAuditEvent:
        event_type_map = {
            "approve":  ReviewAuditEventType.DECISION_APPROVED,
            "reject":   ReviewAuditEventType.DECISION_REJECTED,
            "override_ai": ReviewAuditEventType.DECISION_OVERRIDE,
            "request_more_information": ReviewAuditEventType.INFO_REQUESTED,
            "escalate_further": ReviewAuditEventType.CASE_ESCALATED,
        }
        return await self.record(
            event_type=event_type_map.get(action, ReviewAuditEventType.DECISION_APPROVED),
            case_id=case_id, actor_id=reviewer_id, actor_role="reviewer",
            action=action, reason=reviewer_notes,
            ai_confidence_at_action=ai_confidence,
            payload={
                "agreed_with_ai": agreed_with_ai,
                "info_requested": info_requested or [],
            },
            ip_address=ip_address, user_agent=user_agent,
        )

    async def record_sla_breach(
        self, *, case_id: str, sla_hours: int, elapsed_hours: float,
    ) -> ReviewAuditEvent:
        return await self.record(
            event_type=ReviewAuditEventType.SLA_BREACHED,
            case_id=case_id, actor_id="system",
            payload={"sla_hours": sla_hours, "elapsed_hours": elapsed_hours},
            reason="SLA deadline passed",
        )

    async def record_notification(
        self, *, case_id: str, recipient_id: str, kind: str, channel: str,
        success: bool, failed_reason: str | None = None,
    ) -> ReviewAuditEvent:
        return await self.record(
            event_type=(
                ReviewAuditEventType.NOTIFICATION_SENT if success
                else ReviewAuditEventType.NOTIFICATION_FAILED
            ),
            case_id=case_id, actor_id="system",
            payload={
                "recipient_id": recipient_id, "kind": kind, "channel": channel,
                "failed_reason": failed_reason,
            },
        )

    # ─── Integrity ───────────────────────────────────────────────────────────

    def _compute_checksum(self, event: ReviewAuditEvent) -> str:
        dump = event.model_dump(mode="json", exclude={"checksum", "created_at"})
        canonical = json.dumps(dump, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def verify_checksum(self, event: ReviewAuditEvent) -> bool:
        if not event.checksum:
            return False
        return event.checksum == self._compute_checksum(event)
