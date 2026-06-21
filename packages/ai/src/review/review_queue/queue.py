"""
ReviewQueue — case lifecycle management.

Backends:
- InMemoryQueueBackend: tests/dev.
- PostgresQueueBackend (skeleton): production swap.

Queue operations:
- enqueue(case)            — add a new case (computes SLA deadline)
- get(case_id)             — fetch one case
- list(filter)             — list cases with filtering + sorting
- claim(case_id, reviewer) — atomically claim for in-progress
- update_status(...)       — transition state
- record_decision(...)     — store reviewer's decision
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any, Protocol
from pydantic import BaseModel, Field

from ..schemas.review import (
    ReviewCase, ReviewStatus, ReviewTier, ReviewPriority,
    ReviewDecision,
)
from .sla_tracker import SLATracker, SLAStatus

logger = logging.getLogger(__name__)


# ─── Filter spec ─────────────────────────────────────────────────────────────

class QueueFilter(BaseModel):
    """Filter spec for queue listing."""
    status: ReviewStatus | None = None
    statuses: list[ReviewStatus] | None = None
    tier: ReviewTier | None = None
    priority: ReviewPriority | None = None
    priorities: list[ReviewPriority] | None = None
    assigned_to: str | None = None
    unassigned_only: bool = False
    program_code: str | None = None
    citizen_id: str | None = None
    sla_status: SLAStatus | None = None

    # Sort + limit
    sort_by: str = Field(
        "smart",
        description="smart | created_at | sla_deadline | priority | confidence",
    )
    sort_desc: bool = False
    limit: int = Field(50, ge=1, le=500)
    offset: int = Field(0, ge=0)


# ─── Backend protocol ────────────────────────────────────────────────────────

class QueueBackend(Protocol):
    async def insert(self, case: ReviewCase) -> None: ...
    async def get(self, case_id: str) -> ReviewCase | None: ...
    async def list_all(self) -> list[ReviewCase]: ...
    async def update(self, case: ReviewCase) -> None: ...


# ─── In-memory backend ───────────────────────────────────────────────────────

class InMemoryQueueBackend:
    """In-memory backend with per-record locks for atomic claim()."""

    def __init__(self):
        self._cases: dict[str, ReviewCase] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    async def insert(self, case: ReviewCase) -> None:
        if case.case_id in self._cases:
            raise ValueError(f"Case {case.case_id} already exists")
        self._cases[case.case_id] = case
        self._locks[case.case_id] = asyncio.Lock()

    async def get(self, case_id: str) -> ReviewCase | None:
        return self._cases.get(case_id)

    async def list_all(self) -> list[ReviewCase]:
        return list(self._cases.values())

    async def update(self, case: ReviewCase) -> None:
        if case.case_id not in self._cases:
            raise ValueError(f"Case {case.case_id} does not exist")
        self._cases[case.case_id] = case

    def _lock(self, case_id: str) -> asyncio.Lock:
        if case_id not in self._locks:
            self._locks[case_id] = asyncio.Lock()
        return self._locks[case_id]


# ─── Sort weights ────────────────────────────────────────────────────────────

PRIORITY_WEIGHT = {
    ReviewPriority.URGENT: 0,
    ReviewPriority.HIGH:   1,
    ReviewPriority.MEDIUM: 2,
    ReviewPriority.LOW:    3,
}

SLA_WEIGHT = {
    SLAStatus.BREACHED: 0,
    SLAStatus.CRITICAL: 1,
    SLAStatus.WARNING:  2,
    SLAStatus.OK:       3,
}


# ─── The queue ───────────────────────────────────────────────────────────────

class ReviewQueue:
    """
    Case-queue manager.

    Stateless beyond its backend — safe for use across requests.
    All state transitions are guarded by per-case locks for atomic claim().
    """

    def __init__(
        self,
        backend: QueueBackend | None = None,
        sla_tracker: SLATracker | None = None,
    ):
        self.backend = backend or InMemoryQueueBackend()
        self.sla_tracker = sla_tracker or SLATracker()

    # ─── Enqueue ─────────────────────────────────────────────────────────────

    async def enqueue(self, case: ReviewCase) -> ReviewCase:
        """Add a case to the queue. Computes SLA deadline if not set."""
        if case.sla_deadline is None or case.sla_deadline <= case.created_at:
            case.sla_deadline = self.sla_tracker.compute_deadline(
                created_at=case.created_at, sla_hours=case.sla_hours,
            )
        case.status = case.status or ReviewStatus.PENDING
        await self.backend.insert(case)
        logger.info(
            "queue.enqueued",
            extra={
                "case_id": case.case_id, "tier": case.tier.value,
                "priority": case.priority.value, "sla_hours": case.sla_hours,
            },
        )
        return case

    # ─── Reads ───────────────────────────────────────────────────────────────

    async def get(self, case_id: str) -> ReviewCase | None:
        case = await self.backend.get(case_id)
        if case is not None:
            self._update_sla_breached_flag(case)
        return case

    async def list(self, filter: QueueFilter | None = None) -> list[ReviewCase]:
        filter = filter or QueueFilter()
        all_cases = await self.backend.list_all()
        for c in all_cases:
            self._update_sla_breached_flag(c)

        filtered = [c for c in all_cases if self._matches(c, filter)]
        sorted_cases = self._sort(filtered, filter.sort_by, filter.sort_desc)
        return sorted_cases[filter.offset : filter.offset + filter.limit]

    async def count(self, filter: QueueFilter | None = None) -> int:
        filter = filter or QueueFilter()
        all_cases = await self.backend.list_all()
        return sum(1 for c in all_cases if self._matches(c, filter))

    # ─── Transitions ─────────────────────────────────────────────────────────

    async def claim(self, case_id: str, reviewer_id: str) -> ReviewCase:
        """
        Atomically claim a case for a reviewer.

        Transitions PENDING/ASSIGNED → IN_PROGRESS.
        Raises if case is already in_progress by a different reviewer or completed.
        """
        lock = self._get_lock(case_id)
        async with lock:
            case = await self.backend.get(case_id)
            if case is None:
                raise ValueError(f"Case {case_id} not found")
            if case.status == ReviewStatus.COMPLETED:
                raise ValueError(f"Case {case_id} is already completed")
            if (
                case.status == ReviewStatus.IN_PROGRESS
                and case.assigned_to is not None
                and case.assigned_to != reviewer_id
            ):
                raise ValueError(
                    f"Case {case_id} is already in progress by {case.assigned_to}"
                )

            now = datetime.utcnow()
            case.status = ReviewStatus.IN_PROGRESS
            case.assigned_to = reviewer_id
            if case.assigned_at is None:
                case.assigned_at = now
            case.started_at = case.started_at or now
            case.updated_at = now
            await self.backend.update(case)
            return case

    async def assign(self, case_id: str, reviewer_id: str) -> ReviewCase:
        """Assign without claiming — transitions PENDING → ASSIGNED."""
        lock = self._get_lock(case_id)
        async with lock:
            case = await self.backend.get(case_id)
            if case is None:
                raise ValueError(f"Case {case_id} not found")
            now = datetime.utcnow()
            case.assigned_to = reviewer_id
            case.assigned_at = now
            if case.status == ReviewStatus.PENDING:
                case.status = ReviewStatus.ASSIGNED
            case.updated_at = now
            await self.backend.update(case)
            return case

    async def reassign(self, case_id: str, new_reviewer_id: str, reason: str = "") -> ReviewCase:
        """Reassign an in-progress case to a new reviewer."""
        lock = self._get_lock(case_id)
        async with lock:
            case = await self.backend.get(case_id)
            if case is None:
                raise ValueError(f"Case {case_id} not found")
            if case.status == ReviewStatus.COMPLETED:
                raise ValueError(f"Cannot reassign completed case {case_id}")
            case.assigned_to = new_reviewer_id
            case.assigned_at = datetime.utcnow()
            case.reassignment_count += 1
            case.status = ReviewStatus.REASSIGNED
            case.updated_at = datetime.utcnow()
            await self.backend.update(case)
            return case

    async def update_status(self, case_id: str, status: ReviewStatus) -> ReviewCase:
        lock = self._get_lock(case_id)
        async with lock:
            case = await self.backend.get(case_id)
            if case is None:
                raise ValueError(f"Case {case_id} not found")
            case.status = status
            case.updated_at = datetime.utcnow()
            if status == ReviewStatus.COMPLETED and case.completed_at is None:
                case.completed_at = datetime.utcnow()
            await self.backend.update(case)
            return case

    async def record_decision(self, case_id: str, decision: ReviewDecision) -> ReviewCase:
        """Attach a final decision and mark the case completed."""
        lock = self._get_lock(case_id)
        async with lock:
            case = await self.backend.get(case_id)
            if case is None:
                raise ValueError(f"Case {case_id} not found")
            now = datetime.utcnow()
            case.final_decision = decision
            case.status = ReviewStatus.COMPLETED
            case.completed_at = now
            case.updated_at = now
            await self.backend.update(case)
            logger.info(
                "queue.decision_recorded",
                extra={
                    "case_id": case_id, "reviewer_id": decision.reviewer_id,
                    "action": decision.action.value,
                    "agreed_with_ai": decision.agreed_with_ai_recommendation,
                },
            )
            return case

    async def escalate_further(self, case_id: str) -> ReviewCase:
        """Mark a case as escalated to higher tier."""
        lock = self._get_lock(case_id)
        async with lock:
            case = await self.backend.get(case_id)
            if case is None:
                raise ValueError(f"Case {case_id} not found")
            case.times_escalated += 1
            case.status = ReviewStatus.ESCALATED
            # Upgrade tier if not already at HARD_REVIEW
            if case.tier == ReviewTier.SOFT_REVIEW:
                case.tier = ReviewTier.HARD_REVIEW
            # Bump priority
            if case.priority == ReviewPriority.LOW:
                case.priority = ReviewPriority.MEDIUM
            elif case.priority == ReviewPriority.MEDIUM:
                case.priority = ReviewPriority.HIGH
            elif case.priority == ReviewPriority.HIGH:
                case.priority = ReviewPriority.URGENT
            case.assigned_to = None
            case.updated_at = datetime.utcnow()
            await self.backend.update(case)
            return case

    # ─── Filter + sort ───────────────────────────────────────────────────────

    def _matches(self, case: ReviewCase, f: QueueFilter) -> bool:
        if f.status and case.status != f.status:
            return False
        if f.statuses and case.status not in f.statuses:
            return False
        if f.tier and case.tier != f.tier:
            return False
        if f.priority and case.priority != f.priority:
            return False
        if f.priorities and case.priority not in f.priorities:
            return False
        if f.assigned_to and case.assigned_to != f.assigned_to:
            return False
        if f.unassigned_only and case.assigned_to is not None:
            return False
        if f.program_code and case.case_package.program_code != f.program_code:
            return False
        if f.citizen_id and case.case_package.citizen_id != f.citizen_id:
            return False
        if f.sla_status is not None:
            sla = self.sla_tracker.status(
                created_at=case.created_at, sla_hours=case.sla_hours,
            )
            if sla.status != f.sla_status:
                return False
        return True

    def _sort(self, cases: list[ReviewCase], sort_by: str, desc: bool) -> list[ReviewCase]:
        if sort_by == "smart":
            # Composite sort: SLA breaches first → priority → SLA deadline
            return sorted(
                cases,
                key=lambda c: (
                    SLA_WEIGHT[self.sla_tracker.status(
                        created_at=c.created_at, sla_hours=c.sla_hours,
                    ).status],
                    PRIORITY_WEIGHT[c.priority],
                    c.sla_deadline,
                ),
            )
        if sort_by == "created_at":
            return sorted(cases, key=lambda c: c.created_at, reverse=desc)
        if sort_by == "sla_deadline":
            return sorted(cases, key=lambda c: c.sla_deadline, reverse=desc)
        if sort_by == "priority":
            return sorted(cases, key=lambda c: PRIORITY_WEIGHT[c.priority], reverse=desc)
        if sort_by == "confidence":
            return sorted(
                cases, key=lambda c: c.case_package.ai_confidence, reverse=desc,
            )
        return cases

    def _update_sla_breached_flag(self, case: ReviewCase) -> None:
        sla = self.sla_tracker.status(
            created_at=case.created_at, sla_hours=case.sla_hours,
        )
        case.sla_breached = sla.status == SLAStatus.BREACHED

    def _get_lock(self, case_id: str) -> asyncio.Lock:
        if isinstance(self.backend, InMemoryQueueBackend):
            return self.backend._lock(case_id)
        # Production backend would use DB row-level locking
        return asyncio.Lock()
