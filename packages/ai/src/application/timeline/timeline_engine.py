"""
TimelineEngine — tracks application lifecycle, computes deadlines and renewals.

Stages:
    Eligibility Confirmed → Documents Gathering → Application Started →
    Ready to Submit → Submitted → Under Review → Approved → Renewal Due

For each program, knows:
- Typical processing days
- Renewal cadence (annual, biannual, etc.)
- When to send renewal reminders (60, 30, 14, 7 days before)
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, date, timedelta
from typing import Any

from ..schemas.timeline import (
    TimelineStage, TimelineEvent, TimelineStep, StageStatus,
    ApplicationTimeline, RenewalReminder,
)

logger = logging.getLogger(__name__)


# ─── Program-specific timing & renewal config ────────────────────────────────

class ProgramTiming:
    """Per-program processing time and renewal cadence."""
    def __init__(
        self,
        typical_processing_days: int,
        expedited_processing_days: int | None,
        renewal_months: int | None,
        renewal_label: str,
    ):
        self.typical_processing_days = typical_processing_days
        self.expedited_processing_days = expedited_processing_days
        self.renewal_months = renewal_months
        self.renewal_label = renewal_label


PROGRAM_TIMING: dict[str, ProgramTiming] = {
    "SNAP":      ProgramTiming(30, 7,  6,  "biannual re-certification"),
    "MEDICAID":  ProgramTiming(45, None, 12, "annual renewal"),
    "CHIP":      ProgramTiming(30, None, 12, "annual renewal"),
    "SSI":       ProgramTiming(120, None, None, "continuous (no renewal)"),
    "SECTION8":  ProgramTiming(730, None, 12, "annual recertification"),
    "VA_HEALTH": ProgramTiming(7, None, None, "continuous (no renewal)"),
    "UI":        ProgramTiming(21, None, None, "weekly certification"),
    "CCDF":      ProgramTiming(45, None, 12, "annual redetermination"),
    "PELL":      ProgramTiming(3, None, 12, "annual FAFSA renewal"),
}

DEFAULT_TIMING = ProgramTiming(30, None, 12, "annual renewal")

# Days before renewal to schedule reminders
RENEWAL_REMINDER_DAYS = [60, 30, 14, 7]


# ─── The engine ──────────────────────────────────────────────────────────────

class TimelineEngine:
    """Build, transition, and render application timelines."""

    def __init__(self, now_fn: Any = None):
        self._now_fn = now_fn or datetime.utcnow

    # ─── Construction ────────────────────────────────────────────────────────

    def initialize(
        self,
        *,
        benefit_id: str,
        program_code: str,
        application_id: str | None = None,
        starting_stage: TimelineStage = TimelineStage.ELIGIBILITY_CONFIRMED,
    ) -> ApplicationTimeline:
        """Build a fresh timeline for a newly-eligible application."""
        now = self._now_fn()
        timing = PROGRAM_TIMING.get(program_code.upper(), DEFAULT_TIMING)

        steps = self._build_default_steps(starting_stage, timing, now)
        timeline = ApplicationTimeline(
            timeline_id=f"timeline_{uuid.uuid4().hex[:10]}",
            application_id=application_id,
            benefit_id=benefit_id,
            program_code=program_code,
            current_stage=starting_stage,
            steps=steps,
            started_at=now,
            estimated_decision_at=None,
            overall_status_label=self._stage_label(starting_stage),
            progress_pct=self._progress_pct(starting_stage),
        )

        timeline.events.append(TimelineEvent(
            event_id=f"evt_{uuid.uuid4().hex[:8]}",
            stage=starting_stage,
            title="Eligibility confirmed",
            description=f"You appear eligible for {program_code}. Let's gather your documents.",
            occurred_at=now,
            actor="ai",
        ))
        return timeline

    # ─── State transitions ───────────────────────────────────────────────────

    def transition(
        self,
        timeline: ApplicationTimeline,
        new_stage: TimelineStage,
        *,
        actor: str = "system",
        title: str | None = None,
        description: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> ApplicationTimeline:
        """Move the timeline to a new stage, recording an event."""
        now = self._now_fn()

        timeline.events.append(TimelineEvent(
            event_id=f"evt_{uuid.uuid4().hex[:8]}",
            stage=new_stage,
            title=title or self._stage_label(new_stage),
            description=description,
            occurred_at=now,
            actor=actor,
            metadata=metadata or {},
        ))

        # Update step statuses based on canonical order
        order = self._canonical_order()
        if new_stage in order:
            new_idx = order.index(new_stage)
            for step in timeline.steps:
                if step.stage not in order:
                    continue
                step_idx = order.index(step.stage)
                if step_idx < new_idx:
                    if step.status != StageStatus.COMPLETED:
                        step.status = StageStatus.COMPLETED
                        step.completed_at = step.completed_at or now
                elif step_idx == new_idx:
                    step.status = StageStatus.ACTIVE
                else:
                    if step.status not in (StageStatus.COMPLETED, StageStatus.SKIPPED):
                        step.status = StageStatus.PENDING

        timeline.current_stage = new_stage
        timeline.overall_status_label = self._stage_label(new_stage)
        timeline.progress_pct = self._progress_pct(new_stage)

        # Stamp timestamps for key transitions
        if new_stage == TimelineStage.SUBMITTED:
            timeline.actual_submission_at = now
            timing = PROGRAM_TIMING.get(timeline.program_code.upper(), DEFAULT_TIMING)
            timeline.estimated_decision_at = now + timedelta(days=timing.typical_processing_days)
        elif new_stage == TimelineStage.APPROVED:
            timeline.actual_decision_at = now
            renewal_date = self._compute_next_renewal_date(timeline.program_code, now.date())
            if renewal_date:
                timeline.next_renewal_date = renewal_date
                timeline.renewal_reminders = self._build_renewal_reminders(
                    benefit_id=timeline.benefit_id,
                    program_code=timeline.program_code,
                    application_id=timeline.application_id,
                    renewal_date=renewal_date,
                )
        elif new_stage == TimelineStage.DENIED:
            timeline.actual_decision_at = now
        elif new_stage == TimelineStage.RENEWAL_COMPLETED:
            renewal_date = self._compute_next_renewal_date(timeline.program_code, now.date())
            if renewal_date:
                timeline.next_renewal_date = renewal_date
                timeline.renewal_reminders = self._build_renewal_reminders(
                    benefit_id=timeline.benefit_id,
                    program_code=timeline.program_code,
                    application_id=timeline.application_id,
                    renewal_date=renewal_date,
                )

        timeline.is_complete = new_stage in (
            TimelineStage.APPROVED, TimelineStage.DENIED, TimelineStage.RENEWAL_COMPLETED,
        )
        return timeline

    # ─── Rendering helpers ───────────────────────────────────────────────────

    def estimate_completion_for_stage(
        self, program_code: str, stage: TimelineStage, base_time: datetime | None = None,
    ) -> str:
        timing = PROGRAM_TIMING.get(program_code.upper(), DEFAULT_TIMING)
        base = base_time or self._now_fn()
        if stage == TimelineStage.UNDER_REVIEW:
            decision = base + timedelta(days=timing.typical_processing_days)
            return decision.strftime("%b %d, %Y")
        if stage == TimelineStage.DOCUMENTS_GATHERING:
            return "today (a few minutes)"
        if stage == TimelineStage.APPLICATION_STARTED:
            return "today (about 30 minutes)"
        if stage == TimelineStage.SUBMITTED:
            return f"{timing.typical_processing_days} days"
        if stage == TimelineStage.APPROVED:
            return f"benefits begin within {min(30, timing.typical_processing_days)} days"
        return ""

    # ─── Internals ───────────────────────────────────────────────────────────

    def _build_default_steps(
        self, starting_stage: TimelineStage, timing: ProgramTiming, now: datetime,
    ) -> list[TimelineStep]:
        order = self._canonical_order()
        steps: list[TimelineStep] = []
        starting_idx = order.index(starting_stage) if starting_stage in order else 0

        for i, stage in enumerate(order):
            if i < starting_idx:
                status = StageStatus.COMPLETED
            elif i == starting_idx:
                status = StageStatus.ACTIVE
            else:
                status = StageStatus.PENDING

            steps.append(TimelineStep(
                stage=stage,
                label=self._stage_label(stage),
                description=self._stage_description(stage),
                status=status,
                completed_at=now if i < starting_idx else None,
                estimated_completion=self.estimate_completion_for_stage("", stage, now),
                icon_hint=self._stage_icon(stage),
                cta_label=self._stage_cta(stage),
                cta_route=self._stage_route(stage),
            ))
        return steps

    @staticmethod
    def _canonical_order() -> list[TimelineStage]:
        return [
            TimelineStage.ELIGIBILITY_CONFIRMED,
            TimelineStage.DOCUMENTS_GATHERING,
            TimelineStage.APPLICATION_STARTED,
            TimelineStage.READY_TO_SUBMIT,
            TimelineStage.SUBMITTED,
            TimelineStage.UNDER_REVIEW,
            TimelineStage.APPROVED,
        ]

    @staticmethod
    def _progress_pct(stage: TimelineStage) -> float:
        pct = {
            TimelineStage.ELIGIBILITY_CONFIRMED: 10,
            TimelineStage.DOCUMENTS_GATHERING:   25,
            TimelineStage.APPLICATION_STARTED:   40,
            TimelineStage.READY_TO_SUBMIT:       55,
            TimelineStage.SUBMITTED:             65,
            TimelineStage.UNDER_REVIEW:          80,
            TimelineStage.ADDITIONAL_INFO_NEEDED: 75,
            TimelineStage.APPROVED:              100,
            TimelineStage.DENIED:                100,
            TimelineStage.APPEAL_FILED:          90,
            TimelineStage.RENEWAL_DUE:           95,
            TimelineStage.RENEWAL_COMPLETED:     100,
        }
        return float(pct.get(stage, 0))

    @staticmethod
    def _stage_label(stage: TimelineStage) -> str:
        return {
            TimelineStage.ELIGIBILITY_CONFIRMED: "Eligibility Confirmed",
            TimelineStage.DOCUMENTS_GATHERING:   "Gathering Documents",
            TimelineStage.APPLICATION_STARTED:   "Application In Progress",
            TimelineStage.READY_TO_SUBMIT:       "Ready to Submit",
            TimelineStage.SUBMITTED:             "Application Submitted",
            TimelineStage.UNDER_REVIEW:          "Under Review",
            TimelineStage.ADDITIONAL_INFO_NEEDED: "More Info Requested",
            TimelineStage.APPROVED:              "Approved",
            TimelineStage.DENIED:                "Denied",
            TimelineStage.APPEAL_FILED:          "Appeal Filed",
            TimelineStage.RENEWAL_DUE:           "Renewal Due",
            TimelineStage.RENEWAL_COMPLETED:     "Renewal Completed",
        }.get(stage, stage.value)

    @staticmethod
    def _stage_description(stage: TimelineStage) -> str:
        return {
            TimelineStage.ELIGIBILITY_CONFIRMED: "We confirmed you may qualify. Let's get your documents ready.",
            TimelineStage.DOCUMENTS_GATHERING:   "Upload the required documents — the AI will check each one.",
            TimelineStage.APPLICATION_STARTED:   "Your application is being filled in. Review when prompted.",
            TimelineStage.READY_TO_SUBMIT:       "All documents verified and form complete. Time to submit.",
            TimelineStage.SUBMITTED:             "Application sent to the agency.",
            TimelineStage.UNDER_REVIEW:          "The agency is reviewing your application.",
            TimelineStage.ADDITIONAL_INFO_NEEDED: "The agency needs a few more details from you.",
            TimelineStage.APPROVED:              "Congrats — your benefits are approved.",
            TimelineStage.DENIED:                "The application was not approved. You may appeal.",
            TimelineStage.APPEAL_FILED:          "Your appeal is being reviewed.",
            TimelineStage.RENEWAL_DUE:           "Time to renew to keep your benefits.",
            TimelineStage.RENEWAL_COMPLETED:     "Your benefits have been renewed.",
        }.get(stage, "")

    @staticmethod
    def _stage_icon(stage: TimelineStage) -> str:
        return {
            TimelineStage.ELIGIBILITY_CONFIRMED: "Sparkles",
            TimelineStage.DOCUMENTS_GATHERING:   "FolderOpen",
            TimelineStage.APPLICATION_STARTED:   "FileText",
            TimelineStage.READY_TO_SUBMIT:       "CheckCircle2",
            TimelineStage.SUBMITTED:             "Send",
            TimelineStage.UNDER_REVIEW:          "Users",
            TimelineStage.APPROVED:              "Award",
            TimelineStage.DENIED:                "AlertCircle",
            TimelineStage.RENEWAL_DUE:           "Clock",
        }.get(stage, "Circle")

    @staticmethod
    def _stage_cta(stage: TimelineStage) -> str | None:
        return {
            TimelineStage.ELIGIBILITY_CONFIRMED: "Start application",
            TimelineStage.DOCUMENTS_GATHERING:   "Upload documents",
            TimelineStage.APPLICATION_STARTED:   "Continue",
            TimelineStage.READY_TO_SUBMIT:       "Review & submit",
            TimelineStage.ADDITIONAL_INFO_NEEDED: "Provide info",
            TimelineStage.APPROVED:              "View next steps",
            TimelineStage.DENIED:                "File appeal",
            TimelineStage.RENEWAL_DUE:           "Renew now",
        }.get(stage)

    @staticmethod
    def _stage_route(stage: TimelineStage) -> str | None:
        return {
            TimelineStage.ELIGIBILITY_CONFIRMED: "/applications/new",
            TimelineStage.DOCUMENTS_GATHERING:   "/documents",
            TimelineStage.APPLICATION_STARTED:   "/applications",
            TimelineStage.READY_TO_SUBMIT:       "/applications/review",
            TimelineStage.RENEWAL_DUE:           "/applications/renew",
        }.get(stage)

    @staticmethod
    def _compute_next_renewal_date(program_code: str, base: date) -> date | None:
        timing = PROGRAM_TIMING.get(program_code.upper(), DEFAULT_TIMING)
        if timing.renewal_months is None:
            return None
        # Approximate months as 30-day units (close enough for reminders)
        return base + timedelta(days=30 * timing.renewal_months)

    def _build_renewal_reminders(
        self, *,
        benefit_id: str, program_code: str, application_id: str | None,
        renewal_date: date,
    ) -> list[RenewalReminder]:
        reminders: list[RenewalReminder] = []
        for days_before in RENEWAL_REMINDER_DAYS:
            remind_at = datetime.combine(
                renewal_date - timedelta(days=days_before),
                datetime.min.time(),
            )
            if remind_at < self._now_fn():
                continue  # in the past; skip
            reminders.append(RenewalReminder(
                reminder_id=f"rem_{uuid.uuid4().hex[:8]}",
                benefit_id=benefit_id,
                program_code=program_code,
                application_id=application_id,
                renewal_due_date=renewal_date,
                remind_at=remind_at,
                days_before=days_before,
                channel="in_app",
                message=(
                    f"Your {program_code} benefits need to be renewed in {days_before} days "
                    f"(by {renewal_date.isoformat()}). Don't let your coverage lapse."
                ),
            ))
        return reminders
