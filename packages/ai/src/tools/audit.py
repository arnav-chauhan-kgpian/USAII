"""Audit event emission tool — every agent decision writes to audit_logs."""
from __future__ import annotations

from typing import Any
from langchain_core.tools import tool
from ..schemas.conversation import AuditEvent, AgentRole


@tool
async def emit_audit_event(
    event_type: str,
    actor: str,
    resource_type: str,
    resource_id: str,
    payload: dict[str, Any] | None = None,
    citizen_id: str | None = None,
    conversation_id: str | None = None,
    confidence: float | None = None,
    is_sensitive: bool = False,
) -> dict:
    """
    Emit an immutable audit event to the audit_logs table.

    Every agent invocation, tool call, eligibility decision, escalation,
    and document validation MUST emit an audit event for full traceability.

    Args:
        event_type: dot-namespaced event (e.g. "intake_agent.profile_updated").
        actor: AgentRole value or system identifier.
        resource_type: "conversation" | "citizen_profile" | "eligibility" | etc.
        resource_id: UUID of the resource.
        payload: Free-form event-specific data.
        citizen_id: Associated citizen (optional).
        conversation_id: Associated conversation (optional).
        confidence: Confidence score if relevant.
        is_sensitive: True if event contains PII.

    Returns:
        The created AuditEvent (also persisted to DB by service layer).
    """
    event = AuditEvent(
        event_type=event_type,
        actor=AgentRole(actor) if actor in [r.value for r in AgentRole] else AgentRole.SYSTEM,
        citizen_id=citizen_id,
        conversation_id=conversation_id,
        resource_type=resource_type,
        resource_id=resource_id,
        payload=payload or {},
        confidence=confidence,
        is_sensitive=is_sensitive,
    )
    # Production: service layer persists to audit_logs table.
    return event.model_dump(mode="json")
