"""
NotificationDispatcher — routes notifications to channel handlers.

Handler protocol allows swapping in real Twilio (SMS), SendGrid (email),
Slack, WebSocket, push providers. Default uses an in-memory log handler.

Audit-aware: every dispatch attempt records to ReviewAuditWriter.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Protocol

from ..schemas.notifications import Notification, NotificationChannel
from ..audit.audit_writer import ReviewAuditWriter

logger = logging.getLogger(__name__)


# ─── Channel handler protocol ────────────────────────────────────────────────

class NotificationChannelHandler(Protocol):
    async def deliver(self, notification: Notification) -> tuple[bool, str | None]:
        """Returns (success, failed_reason). failed_reason None on success."""
        ...


# ─── In-memory handler (test/dev) ────────────────────────────────────────────

class InMemoryChannelHandler:
    """Captures notifications in-memory — used for tests and dev."""

    def __init__(self, simulate_failure_for_kinds: set[str] | None = None):
        self.delivered: list[Notification] = []
        self.failed: list[Notification] = []
        self._simulate_fail = simulate_failure_for_kinds or set()

    async def deliver(self, notification: Notification) -> tuple[bool, str | None]:
        if notification.kind.value in self._simulate_fail:
            self.failed.append(notification)
            return False, "simulated_failure"
        self.delivered.append(notification)
        return True, None


# ─── Dispatcher ──────────────────────────────────────────────────────────────

class NotificationDispatcher:
    """Routes notifications to their channel handlers."""

    DEFAULT_MAX_RETRIES = 3

    def __init__(
        self,
        handlers: dict[NotificationChannel, NotificationChannelHandler] | None = None,
        audit_writer: ReviewAuditWriter | None = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
    ):
        if handlers is None:
            in_memory = InMemoryChannelHandler()
            handlers = {ch: in_memory for ch in NotificationChannel}
        self.handlers = handlers
        self.audit_writer = audit_writer
        self.max_retries = max_retries

    async def dispatch(self, notification: Notification) -> Notification:
        """Dispatch a single notification with retry. Returns updated notification."""
        handler = self.handlers.get(notification.channel)
        if handler is None:
            notification.delivered = False
            notification.failed_reason = f"no_handler_for_channel:{notification.channel.value}"
            await self._audit(notification, success=False)
            return notification

        last_error: str | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                success, failed_reason = await handler.deliver(notification)
                if success:
                    notification.delivered = True
                    notification.sent_at = _now()
                    notification.failed_reason = None
                    notification.retry_count = attempt - 1
                    await self._audit(notification, success=True)
                    return notification
                last_error = failed_reason or "delivery_failed"
            except Exception as e:
                last_error = f"exception:{e}"
                logger.exception("dispatch.exception", extra={"notification_id": notification.notification_id})

            if attempt < self.max_retries:
                await asyncio.sleep(min(2 ** attempt, 10))

        notification.delivered = False
        notification.failed_reason = last_error
        notification.retry_count = self.max_retries
        await self._audit(notification, success=False)
        return notification

    async def dispatch_batch(self, notifications: list[Notification]) -> list[Notification]:
        results = await asyncio.gather(
            *(self.dispatch(n) for n in notifications),
            return_exceptions=False,
        )
        return list(results)

    async def _audit(self, notification: Notification, success: bool) -> None:
        if self.audit_writer is None or notification.case_id is None:
            return
        try:
            await self.audit_writer.record_notification(
                case_id=notification.case_id,
                recipient_id=notification.recipient_id,
                kind=notification.kind.value,
                channel=notification.channel.value,
                success=success,
                failed_reason=notification.failed_reason,
            )
        except Exception:
            logger.exception("dispatch.audit_failed", extra={
                "notification_id": notification.notification_id,
            })


def _now():
    from datetime import datetime
    return datetime.utcnow()
