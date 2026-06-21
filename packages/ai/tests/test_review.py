"""Unit tests for the Human-in-the-Loop Review System."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any
import pytest

from src.review import (
    EscalationEngine,
    ReviewQueue, QueueFilter,
    CaseBuilder,
    AssignmentEngine, AssignmentStrategy,
    ReviewAuditWriter, ReviewAuditViewer,
    NotificationDispatcher, render_notification,
    ReviewTier, ReviewPriority, ReviewStatus, ReviewAction, EscalationReason,
    ReviewCase, CasePackage, ReviewerProfile, ReviewerSkill,
    NotificationKind, NotificationChannel,
    ReviewAuditEvent, ReviewAuditEventType,
)
from src.review.escalation.escalation_engine import EscalationDecision
from src.review.review_queue.sla_tracker import SLATracker, SLAStatus
from src.review.notifications.notification_dispatcher import InMemoryChannelHandler


# ─── Fixtures ────────────────────────────────────────────────────────────────

def make_case_package(
    *, citizen_id: str = "c_1", program_code: str = "SNAP",
    confidence: float = 0.55, verdict: str = "partially_eligible",
    eligible: bool = True, blocking_contradictions: int = 0,
) -> CasePackage:
    return CasePackage(
        citizen_id=citizen_id,
        benefit_id="b_snap",
        program_code=program_code,
        program_name="SNAP",
        decision_id="dec_1",
        one_paragraph_summary="Jane, 34, in CA, applying for SNAP.",
        citizen_profile_snapshot={"first_name": "Jane", "age": 34, "state_of_residence": "CA",
                                  "household_size": 3, "annual_income": 28000},
        ai_verdict=verdict,
        ai_confidence=confidence,
        ai_eligible=eligible,
        rules_matched=[], rules_failed=[], rules_indeterminate=[],
        ai_reasoning="...",
        ai_recommendation="approve",
        ai_recommendation_rationale="All requirements met.",
        ai_recommendation_confidence=confidence,
        blocking_contradictions_count=blocking_contradictions,
    )


def make_case(
    *, tier: ReviewTier = ReviewTier.SOFT_REVIEW,
    priority: ReviewPriority = ReviewPriority.MEDIUM,
    sla_hours: int = 24,
    confidence: float = 0.7,
    reasons: list[EscalationReason] | None = None,
    program_code: str = "SNAP",
    required_skills: list[ReviewerSkill] | None = None,
) -> ReviewCase:
    now = datetime.utcnow()
    pkg = make_case_package(confidence=confidence, program_code=program_code)
    return ReviewCase(
        tier=tier, priority=priority,
        reasons=reasons or [EscalationReason.LOW_CONFIDENCE],
        sla_hours=sla_hours,
        sla_deadline=now + timedelta(hours=sla_hours),
        case_package=pkg,
        required_skills=required_skills or [],
    )


def make_reviewer(
    *, user_id: str = "u_1", name: str = "Maria",
    skills: list[ReviewerSkill] | None = None,
    current_load: int = 0, max_cases: int = 5,
    seniority: int = 2, quality: float = 0.95,
    available: bool = True, on_shift: bool = True,
) -> ReviewerProfile:
    return ReviewerProfile(
        user_id=user_id, name=name, email=f"{user_id}@bb.gov",
        skills=skills or [ReviewerSkill.GENERALIST],
        is_available=available, on_shift=on_shift,
        max_concurrent_cases=max_cases,
        current_active_case_count=current_load,
        seniority_level=seniority, quality_score=quality,
    )


# ─── EscalationEngine ────────────────────────────────────────────────────────

class TestEscalationEngine:
    def test_auto_approve_when_high_confidence_and_clean(self):
        engine = EscalationEngine()
        d = engine.decide(ai_confidence=0.92, program_code="SNAP")
        assert d.should_escalate is False
        assert d.tier == ReviewTier.AUTO_APPROVE
        assert d.priority == ReviewPriority.LOW

    def test_soft_review_in_middle_band(self):
        engine = EscalationEngine()
        d = engine.decide(ai_confidence=0.72, program_code="SNAP")
        assert d.should_escalate is True
        assert d.tier == ReviewTier.SOFT_REVIEW
        assert EscalationReason.LOW_CONFIDENCE not in d.reasons  # 0.72 ≥ 0.60

    def test_hard_review_when_low(self):
        engine = EscalationEngine()
        d = engine.decide(ai_confidence=0.45, program_code="SNAP")
        assert d.tier == ReviewTier.HARD_REVIEW
        assert d.priority == ReviewPriority.HIGH
        assert EscalationReason.LOW_CONFIDENCE in d.reasons

    def test_urgent_priority_on_very_low_confidence(self):
        engine = EscalationEngine()
        d = engine.decide(ai_confidence=0.30, program_code="SNAP")
        assert d.priority == ReviewPriority.URGENT
        assert d.sla_hours == 4

    def test_contradictions_force_soft_review(self):
        engine = EscalationEngine()
        d = engine.decide(
            ai_confidence=0.92, program_code="SNAP",
            contradictions=[{"severity": "blocking", "field": "annual_income"}],
        )
        assert d.should_escalate is True
        assert d.tier == ReviewTier.SOFT_REVIEW
        assert EscalationReason.CONTRADICTORY_INFO in d.reasons
        assert d.priority == ReviewPriority.HIGH

    def test_missing_critical_docs(self):
        engine = EscalationEngine()
        d = engine.decide(
            ai_confidence=0.92, missing_critical_documents=["proof_of_income"],
        )
        assert EscalationReason.MISSING_CRITICAL_DOCS in d.reasons
        assert d.tier == ReviewTier.SOFT_REVIEW

    def test_ocr_uncertainty(self):
        engine = EscalationEngine()
        d = engine.decide(
            ai_confidence=0.90,
            ocr_confidences={"doc_1": 0.55, "doc_2": 0.95},
        )
        assert EscalationReason.OCR_UNCERTAINTY in d.reasons

    def test_borderline_income(self):
        engine = EscalationEngine()
        d = engine.decide(
            ai_confidence=0.90,
            borderline_fields=[{"field": "annual_income", "actual": 33000, "threshold": 33500}],
        )
        assert EscalationReason.BORDERLINE_INCOME in d.reasons

    def test_high_value_decision(self):
        engine = EscalationEngine()
        d = engine.decide(
            ai_confidence=0.70, estimated_annual_benefit_usd=15000,
        )
        assert EscalationReason.HIGH_VALUE_DECISION in d.reasons
        assert d.priority == ReviewPriority.HIGH

    def test_sensitive_case_is_urgent(self):
        engine = EscalationEngine()
        d = engine.decide(
            ai_confidence=0.80, sensitive_case_flags=["domestic_violence"],
        )
        assert d.priority == ReviewPriority.URGENT
        assert d.sla_hours == 4
        assert EscalationReason.SENSITIVE_CASE in d.reasons
        assert ReviewerSkill.DV_TRAINED in d.required_skills

    def test_citizen_requested_human(self):
        engine = EscalationEngine()
        d = engine.decide(ai_confidence=0.95, citizen_requested_human=True)
        assert d.should_escalate is True
        assert EscalationReason.CITIZEN_REQUESTED in d.reasons

    def test_required_skills_per_program(self):
        engine = EscalationEngine()
        snap = engine.decide(ai_confidence=0.55, program_code="SNAP")
        assert ReviewerSkill.SNAP_SPECIALIST in snap.required_skills
        medicaid = engine.decide(ai_confidence=0.55, program_code="MEDICAID")
        assert ReviewerSkill.MEDICAID_SPECIALIST in medicaid.required_skills

    def test_estimated_review_time_scales(self):
        engine = EscalationEngine()
        soft = engine.decide(ai_confidence=0.70)
        hard = engine.decide(ai_confidence=0.40, contradictions=[{"severity": "blocking"}])
        assert hard.estimated_review_minutes > soft.estimated_review_minutes

    def test_sla_hours_map_to_priority(self):
        engine = EscalationEngine()
        assert engine.estimate_sla_hours(ReviewPriority.URGENT) == 4
        assert engine.estimate_sla_hours(ReviewPriority.HIGH) == 12
        assert engine.estimate_sla_hours(ReviewPriority.MEDIUM) == 24
        assert engine.estimate_sla_hours(ReviewPriority.LOW) == 48


# ─── CaseBuilder ─────────────────────────────────────────────────────────────

class TestCaseBuilder:
    def test_builds_from_minimal_inputs(self):
        class FakeProfile:
            def __init__(self):
                self.first_name = "Jane"
                self.age = 34
                self.state_of_residence = "CA"
                self.household_size = 3
                self.annual_income = 28000.0
                self.confidence_score = 0.95
            def model_dump(self, mode="json"):
                return self.__dict__

        class FakeResponse:
            decision_id = "dec_1"
            benefit_id = "b_snap"
            program_code = "SNAP"
            program_name = "SNAP"
            verdict = type("V", (), {"value": "partially_eligible"})()
            confidence = 0.62
            eligible = True
            matched_rules = []
            failed_rules = []
            reasoning = "test reasoning"
            confidence_breakdown = {"overall": 0.62, "tier": "medium"}
            citations = []
            missing_information = []
            audit_record_id = "elig_audit_1"

        builder = CaseBuilder()
        pkg = builder.build(
            citizen_id="c_42",
            citizen_profile=FakeProfile(),
            eligibility_response=FakeResponse(),
        )
        assert pkg.citizen_id == "c_42"
        assert pkg.program_code == "SNAP"
        assert pkg.ai_confidence == 0.62
        assert pkg.ai_recommendation in ("approve", "request_more_information")
        assert "Jane" in pkg.one_paragraph_summary

    def test_blocking_contradictions_change_recommendation(self):
        class FakeProfile:
            def model_dump(self, mode="json"):
                return {"first_name": "Jane"}

        class FakeResponse:
            decision_id = "d1"; benefit_id = "b"; program_code = "SNAP"; program_name = "SNAP"
            verdict = type("V", (), {"value": "eligible"})(); confidence = 0.75
            eligible = True; matched_rules = []; failed_rules = []
            reasoning = ""; confidence_breakdown = {}; citations = []
            missing_information = []; audit_record_id = None

        builder = CaseBuilder()
        pkg = builder.build(
            citizen_id="c_1",
            citizen_profile=FakeProfile(),
            eligibility_response=FakeResponse(),
            contradictions=[{
                "severity": "blocking", "field": "annual_income",
                "citizen_provided": 28000, "document_says": 44000,
                "description": "Income mismatch",
                "delta_pct": 0.36,
            }],
        )
        assert pkg.blocking_contradictions_count == 1
        assert pkg.ai_recommendation == "request_more_information"
        assert "contradiction" in pkg.one_paragraph_summary.lower()


# ─── ReviewQueue ─────────────────────────────────────────────────────────────

class TestReviewQueue:
    @pytest.mark.asyncio
    async def test_enqueue_and_get(self):
        queue = ReviewQueue()
        case = make_case()
        await queue.enqueue(case)
        fetched = await queue.get(case.case_id)
        assert fetched is not None
        assert fetched.case_id == case.case_id

    @pytest.mark.asyncio
    async def test_atomic_claim_prevents_double_assignment(self):
        queue = ReviewQueue()
        case = make_case()
        await queue.enqueue(case)
        claimed = await queue.claim(case.case_id, "u_1")
        assert claimed.assigned_to == "u_1"
        assert claimed.status == ReviewStatus.IN_PROGRESS
        # Different reviewer trying to claim — fails
        with pytest.raises(ValueError, match="already in progress"):
            await queue.claim(case.case_id, "u_2")

    @pytest.mark.asyncio
    async def test_claim_idempotent_for_same_reviewer(self):
        queue = ReviewQueue()
        case = make_case()
        await queue.enqueue(case)
        await queue.claim(case.case_id, "u_1")
        claimed_again = await queue.claim(case.case_id, "u_1")
        assert claimed_again.assigned_to == "u_1"

    @pytest.mark.asyncio
    async def test_list_filter_by_status(self):
        queue = ReviewQueue()
        c1 = make_case(); c2 = make_case()
        await queue.enqueue(c1); await queue.enqueue(c2)
        await queue.claim(c2.case_id, "u_1")
        pending = await queue.list(QueueFilter(status=ReviewStatus.PENDING))
        in_progress = await queue.list(QueueFilter(status=ReviewStatus.IN_PROGRESS))
        assert len(pending) == 1
        assert len(in_progress) == 1
        assert pending[0].case_id == c1.case_id

    @pytest.mark.asyncio
    async def test_smart_sort_urgent_first(self):
        queue = ReviewQueue()
        low = make_case(priority=ReviewPriority.LOW)
        urgent = make_case(priority=ReviewPriority.URGENT)
        await queue.enqueue(low); await queue.enqueue(urgent)
        results = await queue.list(QueueFilter(sort_by="smart"))
        assert results[0].priority == ReviewPriority.URGENT

    @pytest.mark.asyncio
    async def test_record_decision_completes_case(self):
        queue = ReviewQueue()
        case = make_case()
        await queue.enqueue(case)
        from src.review.schemas.review import ReviewDecision
        decision = ReviewDecision(
            case_id=case.case_id, reviewer_id="u_1", action=ReviewAction.APPROVE,
            reviewer_notes="All requirements met after spot-checking income.",
            agreed_with_ai_recommendation=True,
        )
        updated = await queue.record_decision(case.case_id, decision)
        assert updated.status == ReviewStatus.COMPLETED
        assert updated.final_decision is not None

    @pytest.mark.asyncio
    async def test_reassign_increments_count(self):
        queue = ReviewQueue()
        case = make_case()
        await queue.enqueue(case)
        await queue.claim(case.case_id, "u_1")
        reassigned = await queue.reassign(case.case_id, "u_2", "schedule change")
        assert reassigned.assigned_to == "u_2"
        assert reassigned.reassignment_count == 1

    @pytest.mark.asyncio
    async def test_escalate_further_upgrades_tier(self):
        queue = ReviewQueue()
        case = make_case(tier=ReviewTier.SOFT_REVIEW, priority=ReviewPriority.MEDIUM)
        await queue.enqueue(case)
        escalated = await queue.escalate_further(case.case_id)
        assert escalated.tier == ReviewTier.HARD_REVIEW
        assert escalated.priority == ReviewPriority.HIGH
        assert escalated.times_escalated == 1


# ─── SLATracker ──────────────────────────────────────────────────────────────

class TestSLATracker:
    def test_ok_status_when_plenty_of_time(self):
        tracker = SLATracker()
        info = tracker.status(created_at=datetime.utcnow(), sla_hours=24)
        assert info.status == SLAStatus.OK
        assert info.hours_remaining > 20

    def test_breached_when_past_deadline(self):
        tracker = SLATracker()
        info = tracker.status(
            created_at=datetime.utcnow() - timedelta(hours=30), sla_hours=24,
        )
        assert info.status == SLAStatus.BREACHED
        assert info.hours_remaining < 0

    def test_warning_when_75_pct_used(self):
        tracker = SLATracker()
        info = tracker.status(
            created_at=datetime.utcnow() - timedelta(hours=19), sla_hours=24,
        )
        assert info.status in (SLAStatus.WARNING, SLAStatus.CRITICAL)


# ─── AssignmentEngine ────────────────────────────────────────────────────────

class TestAssignmentEngine:
    def test_least_loaded_strategy(self):
        engine = AssignmentEngine(strategy=AssignmentStrategy.LEAST_LOADED)
        case = make_case()
        r1 = make_reviewer(user_id="u_1", current_load=4)
        r2 = make_reviewer(user_id="u_2", current_load=1)
        result = engine.assign(case, [r1, r2])
        assert result.reviewer_id == "u_2"

    def test_skill_weighted_strategy_prefers_specialist(self):
        engine = AssignmentEngine(strategy=AssignmentStrategy.SKILL_WEIGHTED)
        case = make_case(required_skills=[ReviewerSkill.SNAP_SPECIALIST])
        generalist = make_reviewer(user_id="u_1", skills=[ReviewerSkill.GENERALIST])
        specialist = make_reviewer(user_id="u_2",
                                   skills=[ReviewerSkill.SNAP_SPECIALIST, ReviewerSkill.GENERALIST])
        result = engine.assign(case, [generalist, specialist])
        assert result.reviewer_id == "u_2"

    def test_skips_unavailable_reviewers(self):
        engine = AssignmentEngine()
        case = make_case()
        unavailable = make_reviewer(user_id="u_1", available=False)
        available = make_reviewer(user_id="u_2", available=True)
        result = engine.assign(case, [unavailable, available])
        assert result.reviewer_id == "u_2"
        assert "u_1" in result.candidates_skipped

    def test_skips_at_capacity(self):
        engine = AssignmentEngine()
        case = make_case()
        full = make_reviewer(user_id="u_1", current_load=5, max_cases=5)
        free = make_reviewer(user_id="u_2", current_load=2)
        result = engine.assign(case, [full, free])
        assert result.reviewer_id == "u_2"

    def test_hard_review_requires_senior(self):
        engine = AssignmentEngine()
        case = make_case(tier=ReviewTier.HARD_REVIEW)
        junior = make_reviewer(user_id="u_1", seniority=1)
        senior = make_reviewer(user_id="u_2", seniority=4)
        result = engine.assign(case, [junior, senior])
        assert result.reviewer_id == "u_2"

    def test_sensitive_case_requires_dv_training(self):
        engine = AssignmentEngine()
        case = make_case(required_skills=[ReviewerSkill.DV_TRAINED])
        untrained = make_reviewer(user_id="u_1", seniority=4)
        trained = make_reviewer(
            user_id="u_2", skills=[ReviewerSkill.DV_TRAINED, ReviewerSkill.SENIOR], seniority=4,
        )
        result = engine.assign(case, [untrained, trained])
        assert result.reviewer_id == "u_2"

    def test_returns_none_when_no_eligible(self):
        engine = AssignmentEngine()
        case = make_case(tier=ReviewTier.HARD_REVIEW)
        junior = make_reviewer(user_id="u_1", seniority=1)
        result = engine.assign(case, [junior])
        assert result.reviewer_id is None
        assert "No eligible" in result.rationale


# ─── ReviewAuditWriter ───────────────────────────────────────────────────────

class TestReviewAudit:
    @pytest.mark.asyncio
    async def test_record_decision_with_checksum(self):
        writer = ReviewAuditWriter()
        event = await writer.record_decision(
            case_id="case_1", reviewer_id="u_1", action="approve",
            reviewer_notes="All checks passed; approving.",
            agreed_with_ai=True, ai_confidence=0.87,
        )
        assert event.checksum is not None
        assert writer.verify_checksum(event) is True

    @pytest.mark.asyncio
    async def test_tampered_event_fails_integrity(self):
        writer = ReviewAuditWriter()
        event = await writer.record_decision(
            case_id="case_1", reviewer_id="u_1", action="approve",
            reviewer_notes="approving.", agreed_with_ai=True,
        )
        event.reason = "different reason"
        assert writer.verify_checksum(event) is False

    @pytest.mark.asyncio
    async def test_audit_is_append_only(self):
        writer = ReviewAuditWriter()
        event = await writer.record(
            event_type=ReviewAuditEventType.CASE_CREATED,
            case_id="case_1", actor_id="ai_agent",
        )
        with pytest.raises(ValueError, match="append-only"):
            await writer.backend.insert(event)

    @pytest.mark.asyncio
    async def test_viewer_renders_case_history(self):
        writer = ReviewAuditWriter()
        await writer.record(
            event_type=ReviewAuditEventType.CASE_CREATED,
            case_id="case_1", actor_id="ai_agent",
        )
        await writer.record_decision(
            case_id="case_1", reviewer_id="u_1", action="approve",
            reviewer_notes="ok", agreed_with_ai=True,
        )
        viewer = ReviewAuditViewer(writer=writer)
        history = await viewer.render_case_history("case_1")
        assert history.total_events == 2
        assert history.integrity_verified_count == 2
        assert len(history.decisions) == 1

    @pytest.mark.asyncio
    async def test_reviewer_stats(self):
        writer = ReviewAuditWriter()
        await writer.record_decision(
            case_id="c1", reviewer_id="u_1", action="approve",
            reviewer_notes="ok", agreed_with_ai=True,
        )
        await writer.record_decision(
            case_id="c2", reviewer_id="u_1", action="reject",
            reviewer_notes="declined", agreed_with_ai=False,
        )
        viewer = ReviewAuditViewer(writer=writer)
        stats = await viewer.reviewer_stats("u_1")
        assert stats["total_decisions"] == 2
        assert stats["approved"] == 1
        assert stats["rejected"] == 1
        assert stats["agreed_with_ai_count"] == 1
        assert stats["ai_agreement_rate"] == 0.5


# ─── Notifications ───────────────────────────────────────────────────────────

class TestNotifications:
    def test_render_review_required_subject(self):
        notif = render_notification(
            kind=NotificationKind.REVIEW_REQUIRED,
            recipient_id="u_1", recipient_role="reviewer",
            case_id="case_1",
            context={"program_code": "SNAP", "ai_confidence": 0.55,
                     "sla_hours": 24, "tier": "soft_review"},
        )
        assert "SNAP" in notif.subject
        assert "55%" in notif.body
        assert notif.cta_url == "/review/case_1"

    def test_citizen_notifications_warm_tone(self):
        notif = render_notification(
            kind=NotificationKind.CASE_APPROVED,
            recipient_id="c_1", recipient_role="citizen",
            case_id="case_1",
            context={"program_code": "SNAP", "monthly_benefit_usd": 586},
        )
        assert "approved" in notif.subject.lower()
        assert "$586" in notif.body

    def test_sla_breached_is_urgent(self):
        notif = render_notification(
            kind=NotificationKind.SLA_BREACHED,
            recipient_id="u_1", case_id="case_1",
            context={"program_code": "SNAP"},
        )
        from src.review.schemas.notifications import NotificationPriority
        assert notif.priority == NotificationPriority.URGENT

    @pytest.mark.asyncio
    async def test_dispatcher_delivers_to_handler(self):
        handler = InMemoryChannelHandler()
        dispatcher = NotificationDispatcher(
            handlers={ch: handler for ch in NotificationChannel}
        )
        notif = render_notification(
            kind=NotificationKind.REVIEW_REQUIRED,
            recipient_id="u_1", case_id="case_1",
            context={"program_code": "SNAP"},
        )
        result = await dispatcher.dispatch(notif)
        assert result.delivered is True
        assert len(handler.delivered) == 1

    @pytest.mark.asyncio
    async def test_dispatcher_retries_on_failure(self):
        handler = InMemoryChannelHandler(simulate_failure_for_kinds={"review_required"})
        dispatcher = NotificationDispatcher(
            handlers={ch: handler for ch in NotificationChannel}, max_retries=2,
        )
        notif = render_notification(
            kind=NotificationKind.REVIEW_REQUIRED,
            recipient_id="u_1", case_id="case_1",
            context={"program_code": "SNAP"},
        )
        result = await dispatcher.dispatch(notif)
        assert result.delivered is False
        assert result.failed_reason is not None


# ─── End-to-end flow ─────────────────────────────────────────────────────────

class TestEndToEndFlow:
    @pytest.mark.asyncio
    async def test_full_escalation_to_decision_flow(self):
        engine = EscalationEngine()
        queue = ReviewQueue()
        assignment_engine = AssignmentEngine()
        writer = ReviewAuditWriter()
        handler = InMemoryChannelHandler()
        dispatcher = NotificationDispatcher(
            handlers={ch: handler for ch in NotificationChannel},
            audit_writer=writer,
        )

        # 1) Escalation decision
        d = engine.decide(
            ai_confidence=0.55, program_code="SNAP",
            contradictions=[{"severity": "blocking", "field": "annual_income"}],
        )
        assert d.should_escalate is True

        # 2) Build a case and enqueue
        case = make_case(
            tier=d.tier, priority=d.priority, sla_hours=d.sla_hours,
            confidence=0.55, reasons=d.reasons, required_skills=d.required_skills,
        )
        await queue.enqueue(case)

        # 3) Audit case creation
        await writer.record_case_created(
            case_id=case.case_id, citizen_id="c_1", ai_confidence=0.55,
            tier=d.tier.value, priority=d.priority.value,
            reasons=[r.value for r in d.reasons],
        )

        # 4) Assign reviewer
        reviewer = make_reviewer(
            user_id="u_maria", name="Maria",
            skills=[ReviewerSkill.SNAP_SPECIALIST, ReviewerSkill.SENIOR],
            seniority=3,
        )
        assignment = assignment_engine.assign(case, [reviewer])
        assert assignment.reviewer_id == "u_maria"
        await queue.assign(case.case_id, "u_maria")
        await writer.record_assignment(
            case_id=case.case_id, reviewer_id="u_maria",
            rationale=assignment.rationale,
        )

        # 5) Notify
        notif = render_notification(
            kind=NotificationKind.REVIEW_REQUIRED,
            recipient_id="u_maria", recipient_role="reviewer",
            case_id=case.case_id,
            context={
                "program_code": "SNAP", "ai_confidence": 0.55,
                "sla_hours": d.sla_hours, "tier": d.tier.value,
                "reasons": [r.value for r in d.reasons],
            },
        )
        await dispatcher.dispatch(notif)

        # 6) Reviewer claims and approves
        await queue.claim(case.case_id, "u_maria")
        from src.review.schemas.review import ReviewDecision
        decision = ReviewDecision(
            case_id=case.case_id, reviewer_id="u_maria",
            action=ReviewAction.REQUEST_INFO,
            reviewer_notes="Income discrepancy needs clarification before final decision.",
            agreed_with_ai_recommendation=True,
            info_requested_from_citizen=["Please confirm your current annual income."],
        )
        await queue.record_decision(case.case_id, decision)
        await writer.record_decision(
            case_id=case.case_id, reviewer_id="u_maria",
            action="request_more_information",
            reviewer_notes=decision.reviewer_notes,
            agreed_with_ai=True, ai_confidence=0.55,
            info_requested=decision.info_requested_from_citizen,
        )

        # Citizen-facing notification
        await dispatcher.dispatch(render_notification(
            kind=NotificationKind.INFO_REQUESTED,
            recipient_id="c_1", recipient_role="citizen", case_id=case.case_id,
            context={
                "questions": decision.info_requested_from_citizen,
                "program_code": "SNAP",
            },
        ))

        # Verify final state
        final = await queue.get(case.case_id)
        assert final.status == ReviewStatus.COMPLETED
        assert final.final_decision.action == ReviewAction.REQUEST_INFO

        viewer = ReviewAuditViewer(writer=writer)
        history = await viewer.render_case_history(case.case_id)
        assert history.total_events >= 4  # created, assigned, decided, notification
        assert history.integrity_failed_count == 0
        assert len(history.decisions) == 1
