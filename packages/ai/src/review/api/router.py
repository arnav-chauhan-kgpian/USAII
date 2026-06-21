"""
FastAPI router for the review dashboard.

Endpoints:
    GET    /review/cases                — list with filters
    GET    /review/cases/:id            — full case detail + audit timeline
    POST   /review/cases/:id/claim      — atomically claim for in-progress
    POST   /review/cases/:id/approve    — approve
    POST   /review/cases/:id/reject     — reject
    POST   /review/cases/:id/request-info — request more info from citizen
    POST   /review/cases/:id/reassign   — reassign to a new reviewer
    POST   /review/cases/:id/escalate   — escalate to higher tier
    GET    /review/audit/:audit_id      — single audit event
    GET    /review/audit/case/:case_id  — full case audit history

Every state-changing endpoint records an audit event and dispatches
appropriate notifications to citizen / reviewer.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Header, Query, Request, status
from fastapi.responses import JSONResponse

from ..schemas.review import (
    ReviewTier, ReviewPriority, ReviewStatus, ReviewAction, ReviewDecision,
)
from ..schemas.notifications import NotificationKind
from ..schemas.audit import ReviewAuditEventType
from ..review_queue.queue import ReviewQueue, QueueFilter
from ..review_queue.sla_tracker import SLATracker, SLAStatus
from ..audit.audit_writer import ReviewAuditWriter
from ..audit.audit_viewer import ReviewAuditViewer
from ..notifications.notification_dispatcher import NotificationDispatcher
from ..notifications.templates import render_notification

from .schemas import (
    CaseListItem, CaseListResponse, CaseDetail, DecisionResponse,
    ApproveRequest, RejectRequest, RequestInfoRequest, ReassignRequest, EscalateRequest,
)

logger = logging.getLogger(__name__)


# ─── Service bundle ──────────────────────────────────────────────────────────

class ReviewServices:
    """
    Bundles the services the router needs.

    Injected via dependency override or passed at router-build time.
    Keeps the router itself simple and testable.
    """
    def __init__(
        self,
        *,
        queue: ReviewQueue,
        audit_writer: ReviewAuditWriter,
        audit_viewer: ReviewAuditViewer,
        notifier: NotificationDispatcher,
        sla_tracker: SLATracker | None = None,
    ):
        self.queue = queue
        self.audit_writer = audit_writer
        self.audit_viewer = audit_viewer
        self.notifier = notifier
        self.sla_tracker = sla_tracker or SLATracker()


# ─── Auth helper (simplified) ────────────────────────────────────────────────

async def get_reviewer_id(
    x_reviewer_id: str | None = Header(None, alias="x-reviewer-id"),
) -> str:
    """
    Extract the reviewer's user_id from the request.

    In production this would parse and verify a JWT — for the hackathon we
    accept an explicit header to keep things simple.
    """
    if not x_reviewer_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing x-reviewer-id header")
    return x_reviewer_id


# ─── Router builder ──────────────────────────────────────────────────────────

def build_review_router(services: ReviewServices) -> APIRouter:
    """Build the FastAPI router for review endpoints."""
    router = APIRouter(prefix="/review", tags=["Human Review"])

    # ─── GET /review/cases ───────────────────────────────────────────────────

    @router.get("/cases", response_model=CaseListResponse)
    async def list_cases(
        status_filter: ReviewStatus | None = Query(None, alias="status"),
        tier: ReviewTier | None = None,
        priority: ReviewPriority | None = None,
        assigned_to: str | None = None,
        unassigned_only: bool = False,
        program_code: str | None = None,
        sla_status_filter: SLAStatus | None = Query(None, alias="sla_status"),
        sort_by: str = "smart",
        limit: int = Query(50, ge=1, le=200),
        offset: int = Query(0, ge=0),
    ) -> CaseListResponse:
        q = QueueFilter(
            status=status_filter, tier=tier, priority=priority,
            assigned_to=assigned_to, unassigned_only=unassigned_only,
            program_code=program_code, sla_status=sla_status_filter,
            sort_by=sort_by, limit=limit, offset=offset,
        )
        cases = await services.queue.list(q)
        items = [_to_list_item(c, services.sla_tracker) for c in cases]

        pending = sum(
            1 for c in cases
            if c.status in (ReviewStatus.PENDING, ReviewStatus.ASSIGNED, ReviewStatus.IN_PROGRESS)
        )
        urgent = sum(1 for c in cases if c.priority == ReviewPriority.URGENT)
        breached = sum(1 for i in items if i.sla_status == SLAStatus.BREACHED)
        critical = sum(1 for i in items if i.sla_status == SLAStatus.CRITICAL)

        return CaseListResponse(
            items=items, total=len(items),
            pending_count=pending, urgent_count=urgent,
            sla_breached_count=breached, sla_critical_count=critical,
        )

    # ─── GET /review/cases/:id ───────────────────────────────────────────────

    @router.get("/cases/{case_id}", response_model=CaseDetail)
    async def get_case(case_id: str) -> CaseDetail:
        case = await services.queue.get(case_id)
        if case is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Case {case_id} not found")
        timeline = await services.audit_viewer.events_for_case(case_id, limit=200)
        timeline_dicts = [e.model_dump(mode="json") for e in timeline]
        sla = services.sla_tracker.status(
            created_at=case.created_at, sla_hours=case.sla_hours,
        )
        return CaseDetail(
            case_id=case.case_id, tier=case.tier, priority=case.priority,
            status=case.status, assigned_to=case.assigned_to,
            sla_deadline=case.sla_deadline,
            hours_remaining=sla.hours_remaining,
            sla_status=sla.status,
            reasons=[r.value for r in case.reasons],
            case_package=case.case_package.model_dump(mode="json"),
            audit_timeline=timeline_dicts,
        )

    # ─── POST /review/cases/:id/claim ────────────────────────────────────────

    @router.post("/cases/{case_id}/claim", response_model=CaseDetail)
    async def claim_case(case_id: str, reviewer_id: str = Depends(get_reviewer_id)):
        try:
            case = await services.queue.claim(case_id, reviewer_id)
        except ValueError as e:
            raise HTTPException(status.HTTP_409_CONFLICT, str(e))
        await services.audit_writer.record(
            event_type=ReviewAuditEventType.CASE_STARTED,
            case_id=case_id, actor_id=reviewer_id, actor_role="reviewer",
            after_state={"status": "in_progress", "assigned_to": reviewer_id},
        )
        return await get_case(case_id)

    # ─── POST /review/cases/:id/approve ──────────────────────────────────────

    @router.post("/cases/{case_id}/approve", response_model=DecisionResponse)
    async def approve_case(
        case_id: str, req: ApproveRequest, request: Request,
        reviewer_id: str = Depends(get_reviewer_id),
    ):
        return await _decide(
            services=services, case_id=case_id, reviewer_id=reviewer_id,
            action=ReviewAction.APPROVE,
            reviewer_notes=req.reviewer_notes,
            agreed_with_ai=req.agreed_with_ai_recommendation,
            cited_rules=req.cited_rules,
            modified_data=req.modified_data,
            info_requested=[],
            time_spent_seconds=req.time_spent_seconds,
            request=request,
        )

    # ─── POST /review/cases/:id/reject ───────────────────────────────────────

    @router.post("/cases/{case_id}/reject", response_model=DecisionResponse)
    async def reject_case(
        case_id: str, req: RejectRequest, request: Request,
        reviewer_id: str = Depends(get_reviewer_id),
    ):
        return await _decide(
            services=services, case_id=case_id, reviewer_id=reviewer_id,
            action=ReviewAction.REJECT,
            reviewer_notes=req.reviewer_notes,
            agreed_with_ai=req.agreed_with_ai_recommendation,
            cited_rules=req.cited_rules,
            modified_data=None,
            info_requested=[],
            time_spent_seconds=req.time_spent_seconds,
            request=request,
        )

    # ─── POST /review/cases/:id/request-info ─────────────────────────────────

    @router.post("/cases/{case_id}/request-info", response_model=DecisionResponse)
    async def request_info(
        case_id: str, req: RequestInfoRequest, request: Request,
        reviewer_id: str = Depends(get_reviewer_id),
    ):
        return await _decide(
            services=services, case_id=case_id, reviewer_id=reviewer_id,
            action=ReviewAction.REQUEST_INFO,
            reviewer_notes=req.reviewer_notes,
            agreed_with_ai=req.agreed_with_ai_recommendation,
            cited_rules=[],
            modified_data=None,
            info_requested=req.info_requested_from_citizen,
            time_spent_seconds=req.time_spent_seconds,
            request=request,
        )

    # ─── POST /review/cases/:id/reassign ─────────────────────────────────────

    @router.post("/cases/{case_id}/reassign", response_model=CaseDetail)
    async def reassign(
        case_id: str, req: ReassignRequest, request: Request,
        reviewer_id: str = Depends(get_reviewer_id),
    ):
        try:
            case = await services.queue.reassign(case_id, req.new_reviewer_id, req.reason)
        except ValueError as e:
            raise HTTPException(status.HTTP_409_CONFLICT, str(e))

        await services.audit_writer.record_assignment(
            case_id=case_id, reviewer_id=req.new_reviewer_id,
            prior_reviewer_id=reviewer_id, rationale=req.reason,
        )
        # Notify new reviewer
        notif = render_notification(
            kind=NotificationKind.REVIEW_REASSIGNED,
            recipient_id=req.new_reviewer_id, recipient_role="reviewer",
            case_id=case_id, citizen_id=case.case_package.citizen_id,
            context={
                "program_code": case.case_package.program_code,
                "prior_reviewer": reviewer_id,
            },
        )
        await services.notifier.dispatch(notif)
        return await get_case(case_id)

    # ─── POST /review/cases/:id/escalate ─────────────────────────────────────

    @router.post("/cases/{case_id}/escalate", response_model=CaseDetail)
    async def escalate(
        case_id: str, req: EscalateRequest,
        reviewer_id: str = Depends(get_reviewer_id),
    ):
        try:
            case = await services.queue.escalate_further(case_id)
        except ValueError as e:
            raise HTTPException(status.HTTP_404_NOT_FOUND, str(e))

        await services.audit_writer.record(
            event_type=ReviewAuditEventType.CASE_ESCALATED,
            case_id=case_id, actor_id=reviewer_id, actor_role="reviewer",
            reason=req.reason,
            after_state={"tier": case.tier.value, "priority": case.priority.value},
        )
        # Notify citizen — reassuring tone
        notif = render_notification(
            kind=NotificationKind.CASE_ESCALATED,
            recipient_id=case.case_package.citizen_id, recipient_role="citizen",
            case_id=case_id, citizen_id=case.case_package.citizen_id,
            context={"program_code": case.case_package.program_code},
        )
        await services.notifier.dispatch(notif)
        return await get_case(case_id)

    # ─── Audit endpoints ─────────────────────────────────────────────────────

    @router.get("/audit/{audit_id}")
    async def get_audit_event(audit_id: str):
        event = await services.audit_viewer.get_event(audit_id)
        if event is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Audit event not found")
        return event.model_dump(mode="json")

    @router.get("/audit/case/{case_id}")
    async def get_case_audit(case_id: str):
        view = await services.audit_viewer.render_case_history(case_id)
        return view.model_dump(mode="json")

    return router


# ─── Decision helper ─────────────────────────────────────────────────────────

async def _decide(
    *,
    services: ReviewServices,
    case_id: str,
    reviewer_id: str,
    action: ReviewAction,
    reviewer_notes: str,
    agreed_with_ai: bool,
    cited_rules: list[str],
    modified_data: dict[str, Any] | None,
    info_requested: list[str],
    time_spent_seconds: int | None,
    request: Request | None,
) -> DecisionResponse:
    case = await services.queue.get(case_id)
    if case is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Case {case_id} not found")
    if case.status == ReviewStatus.COMPLETED:
        raise HTTPException(status.HTTP_409_CONFLICT, "Case already decided")
    if case.assigned_to is not None and case.assigned_to != reviewer_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Case is assigned to another reviewer")

    decision = ReviewDecision(
        case_id=case_id, reviewer_id=reviewer_id, action=action,
        reviewer_notes=reviewer_notes,
        cited_rules=cited_rules,
        agreed_with_ai_recommendation=agreed_with_ai,
        modified_data=modified_data,
        info_requested_from_citizen=info_requested,
        time_spent_seconds=time_spent_seconds,
    )
    case = await services.queue.record_decision(case_id, decision)

    # Audit
    ip = request.client.host if request and request.client else None
    ua = request.headers.get("user-agent") if request else None
    audit_event = await services.audit_writer.record_decision(
        case_id=case_id, reviewer_id=reviewer_id, action=action.value,
        reviewer_notes=reviewer_notes,
        agreed_with_ai=agreed_with_ai,
        ai_confidence=case.case_package.ai_confidence,
        info_requested=info_requested,
        ip_address=ip, user_agent=ua,
    )

    # Notify citizen
    notif_count = 0
    program_code = case.case_package.program_code
    citizen_id = case.case_package.citizen_id
    if action == ReviewAction.APPROVE:
        notif = render_notification(
            kind=NotificationKind.CASE_APPROVED,
            recipient_id=citizen_id, recipient_role="citizen",
            case_id=case_id, citizen_id=citizen_id,
            context={"program_code": program_code},
        )
        await services.notifier.dispatch(notif)
        notif_count += 1
    elif action == ReviewAction.REJECT:
        notif = render_notification(
            kind=NotificationKind.CASE_REJECTED,
            recipient_id=citizen_id, recipient_role="citizen",
            case_id=case_id, citizen_id=citizen_id,
            context={"program_code": program_code, "reason": reviewer_notes[:200]},
        )
        await services.notifier.dispatch(notif)
        notif_count += 1
    elif action == ReviewAction.REQUEST_INFO:
        notif = render_notification(
            kind=NotificationKind.INFO_REQUESTED,
            recipient_id=citizen_id, recipient_role="citizen",
            case_id=case_id, citizen_id=citizen_id,
            context={"questions": info_requested, "program_code": program_code},
        )
        await services.notifier.dispatch(notif)
        notif_count += 1

    return DecisionResponse(
        case_id=case_id, decision_id=decision.decision_id,
        action=action, status=case.status,
        audit_id=audit_event.audit_id,
        notification_count=notif_count,
        message=f"Decision '{action.value}' recorded.",
    )


# ─── List item helper ────────────────────────────────────────────────────────

def _to_list_item(case: Any, sla_tracker: SLATracker) -> CaseListItem:
    sla = sla_tracker.status(created_at=case.created_at, sla_hours=case.sla_hours)
    return CaseListItem(
        case_id=case.case_id,
        citizen_id=case.case_package.citizen_id,
        program_code=case.case_package.program_code,
        program_name=case.case_package.program_name,
        tier=case.tier,
        priority=case.priority,
        status=case.status,
        ai_confidence=case.case_package.ai_confidence,
        ai_verdict=case.case_package.ai_verdict,
        assigned_to=case.assigned_to,
        sla_deadline=case.sla_deadline,
        hours_remaining=sla.hours_remaining,
        sla_status=sla.status,
        one_line_summary=case.case_package.one_paragraph_summary,
        created_at=case.created_at,
        is_high_value=any(r.value == "high_value_decision" for r in case.reasons),
        has_contradictions=case.case_package.blocking_contradictions_count > 0,
        reasons=[r.value for r in case.reasons],
    )
