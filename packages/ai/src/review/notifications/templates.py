"""Notification templates — content for each NotificationKind."""
from __future__ import annotations

from typing import Any
from ..schemas.notifications import Notification, NotificationKind, NotificationPriority


def render_notification(
    *,
    kind: NotificationKind,
    recipient_id: str,
    recipient_role: str = "reviewer",
    case_id: str | None = None,
    citizen_id: str | None = None,
    context: dict[str, Any] | None = None,
    channel: str | None = None,
) -> Notification:
    """
    Build a Notification with the right subject/body/CTA for the given kind.

    Templates use plain language. Reviewer-facing notifications include
    case identifiers and direct CTA routes. Citizen-facing notifications use
    warm, non-bureaucratic language.
    """
    from ..schemas.notifications import NotificationChannel
    ch = NotificationChannel(channel) if channel else _default_channel(kind, recipient_role)
    context = context or {}

    subject, body, cta_label, cta_url, priority = _render_content(kind, context, case_id)

    return Notification(
        kind=kind,
        channel=ch,
        priority=priority,
        recipient_id=recipient_id,
        recipient_role=recipient_role,
        subject=subject,
        body=body,
        cta_label=cta_label,
        cta_url=cta_url,
        case_id=case_id,
        citizen_id=citizen_id,
        metadata={"context": context},
    )


# ─── Content per kind ────────────────────────────────────────────────────────

def _render_content(
    kind: NotificationKind,
    ctx: dict[str, Any],
    case_id: str | None,
) -> tuple[str, str, str | None, str | None, NotificationPriority]:
    program = ctx.get("program_code", "")
    confidence = ctx.get("ai_confidence")
    sla_hours = ctx.get("sla_hours")
    tier = ctx.get("tier")
    reasons = ctx.get("reasons", [])

    if kind == NotificationKind.REVIEW_REQUIRED:
        subject = f"New {tier or 'review'} case: {program}".strip()
        body = (
            f"A new {program or 'benefit'} case needs your review."
            f"{f' AI confidence: {confidence:.0%}.' if confidence else ''}"
            f"{f' SLA: {sla_hours}h.' if sla_hours else ''}"
            f"{(' Triggers: ' + ', '.join(reasons) + '.') if reasons else ''}"
        )
        cta = ("Open case", f"/review/{case_id}" if case_id else "/review")
        prio = NotificationPriority.HIGH if (confidence and confidence < 0.55) else NotificationPriority.NORMAL
        return subject, body, cta[0], cta[1], prio

    if kind == NotificationKind.REVIEW_REASSIGNED:
        prior = ctx.get("prior_reviewer", "another reviewer")
        return (
            f"Case reassigned: {program}",
            f"This {program or 'benefit'} case was reassigned to you from {prior}.",
            "Open case", f"/review/{case_id}" if case_id else None,
            NotificationPriority.NORMAL,
        )

    if kind == NotificationKind.SLA_WARNING:
        return (
            f"SLA warning: {program}",
            f"This {program or 'benefit'} case is approaching its SLA deadline. "
            f"{ctx.get('hours_remaining', 'A few')} hours remaining.",
            "Open case", f"/review/{case_id}" if case_id else None,
            NotificationPriority.HIGH,
        )

    if kind == NotificationKind.SLA_BREACHED:
        return (
            f"SLA breached: {program}",
            f"This case has passed its SLA deadline. Please review immediately or reassign.",
            "Open case", f"/review/{case_id}" if case_id else None,
            NotificationPriority.URGENT,
        )

    if kind == NotificationKind.HIGH_VALUE_DECISION:
        amount = ctx.get("annual_value_usd", "")
        return (
            f"High-value case alert: {program}",
            f"This {program} case involves ~${amount}/year in benefits at "
            f"{(f'{confidence:.0%}' if confidence else 'low')} AI confidence. "
            f"Supervisor visibility recommended.",
            "Review case", f"/review/{case_id}" if case_id else None,
            NotificationPriority.HIGH,
        )

    # Citizen-facing
    if kind == NotificationKind.MORE_DOCS_NEEDED:
        items = ctx.get("items", [])
        body = (
            "We need a couple more documents to keep your application moving:\n"
            + "\n".join(f"  • {i}" for i in items[:5])
            + "\n\nUpload them when you can — your case is ready to proceed once we have them."
        )
        return (
            "More documents needed for your application",
            body, "Upload documents", "/documents",
            NotificationPriority.NORMAL,
        )

    if kind == NotificationKind.CASE_APPROVED:
        amount = ctx.get("monthly_benefit_usd")
        amount_phrase = f" You're approved for about ${amount}/month." if amount else ""
        return (
            f"Good news — your {program} application was approved!",
            f"Congratulations.{amount_phrase} You'll receive details on next steps shortly.",
            "View details", f"/applications",
            NotificationPriority.HIGH,
        )

    if kind == NotificationKind.CASE_REJECTED:
        reason = ctx.get("reason", "")
        return (
            f"Update on your {program} application",
            f"Your {program} application was not approved at this time."
            + (f" Reason: {reason}." if reason else "")
            + " You may appeal this decision or apply for other programs.",
            "View options", f"/applications",
            NotificationPriority.HIGH,
        )

    if kind == NotificationKind.CASE_UNDER_REVIEW:
        return (
            f"Your {program} application is under review",
            f"A case worker is reviewing your application. "
            f"We'll let you know within {sla_hours or 24} hours.",
            "View status", f"/applications",
            NotificationPriority.NORMAL,
        )

    if kind == NotificationKind.INFO_REQUESTED:
        questions = ctx.get("questions", [])
        body = (
            "Your case worker has a few questions to finish reviewing your application:\n"
            + "\n".join(f"  • {q}" for q in questions[:4])
        )
        return (
            "Quick question about your application",
            body, "Answer questions", "/applications/questions",
            NotificationPriority.HIGH,
        )

    if kind == NotificationKind.CASE_ESCALATED:
        return (
            "Your application is getting extra attention",
            f"A senior case worker is now reviewing your {program} application "
            f"to make sure you get the right outcome.",
            "View status", f"/applications",
            NotificationPriority.NORMAL,
        )

    if kind == NotificationKind.UNUSUAL_PATTERN:
        return (
            "Unusual pattern detected",
            ctx.get("description", "An unusual pattern was detected in a case requiring review."),
            "Review case", f"/review/{case_id}" if case_id else None,
            NotificationPriority.HIGH,
        )

    # Default
    return (f"Notification: {kind.value}", "", None, None, NotificationPriority.NORMAL)


def _default_channel(kind: NotificationKind, role: str):
    from ..schemas.notifications import NotificationChannel
    if role == "citizen":
        return NotificationChannel.IN_APP
    if kind in (NotificationKind.SLA_BREACHED, NotificationKind.HIGH_VALUE_DECISION):
        return NotificationChannel.IN_APP   # via WS for real-time
    return NotificationChannel.IN_APP
