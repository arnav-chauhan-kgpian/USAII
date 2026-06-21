"""SLATracker — computes SLA windows, warnings, and breaches."""
from __future__ import annotations

from datetime import datetime, timedelta
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class SLAStatus(str, Enum):
    OK       = "ok"          # plenty of time remaining
    WARNING  = "warning"     # < 25% of SLA window left
    CRITICAL = "critical"    # < 10% of SLA window left
    BREACHED = "breached"    # past deadline


class SLAInfo(BaseModel):
    """SLA status snapshot for a single case."""
    sla_hours: int
    sla_deadline: datetime
    hours_remaining: float
    minutes_remaining: int
    pct_window_used: float = Field(..., ge=0.0)
    status: SLAStatus


class SLATracker:
    """Pure helper for computing SLA status."""

    WARNING_PCT  = 0.75   # warning when > 75% of window consumed
    CRITICAL_PCT = 0.90

    def __init__(self, now_fn: Any = None):
        self._now_fn = now_fn or datetime.utcnow

    def compute_deadline(self, *, created_at: datetime, sla_hours: int) -> datetime:
        return created_at + timedelta(hours=sla_hours)

    def status(self, *, created_at: datetime, sla_hours: int) -> SLAInfo:
        now = self._now_fn()
        deadline = self.compute_deadline(created_at=created_at, sla_hours=sla_hours)
        delta = deadline - now
        hours_remaining = delta.total_seconds() / 3600
        minutes_remaining = int(delta.total_seconds() / 60)
        elapsed_seconds = (now - created_at).total_seconds()
        total_seconds = sla_hours * 3600
        pct_used = elapsed_seconds / total_seconds if total_seconds > 0 else 1.0

        if hours_remaining <= 0:
            sla_status = SLAStatus.BREACHED
        elif pct_used >= self.CRITICAL_PCT:
            sla_status = SLAStatus.CRITICAL
        elif pct_used >= self.WARNING_PCT:
            sla_status = SLAStatus.WARNING
        else:
            sla_status = SLAStatus.OK

        return SLAInfo(
            sla_hours=sla_hours,
            sla_deadline=deadline,
            hours_remaining=round(hours_remaining, 2),
            minutes_remaining=minutes_remaining,
            pct_window_used=round(pct_used, 4),
            status=sla_status,
        )
