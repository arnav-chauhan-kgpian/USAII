"""
Sentinel — Human-in-the-Loop Review System.

The AI must NEVER pretend certainty. When confidence is insufficient or evidence
is contradictory, the case is escalated to a human reviewer with a complete
review package: profile, eligibility result, rule trace, documents, contradictions,
AI recommendation, and audit history.

Review tiers:
    Tier 1   confidence ≥ 0.85   → AUTO_APPROVE
    Tier 2   0.60 ≤ c < 0.85     → SOFT_REVIEW    (human confirms AI recommendation)
    Tier 3   confidence < 0.60   → HARD_REVIEW    (human decides from scratch)

Pipeline:
    EscalationEngine.should_escalate()
        ↓
    CaseBuilder.build()                — assemble CasePackage
        ↓
    ReviewQueue.enqueue()              — add to queue with SLA
        ↓
    AssignmentEngine.assign()          — round-robin / skills-aware
        ↓
    Notification.dispatch()            — notify reviewer
        ↓
    [Reviewer takes action via API]
        ↓
    AuditWriter.record(action)         — immutable trail
        ↓
    Notification.dispatch(decision)    — notify citizen
"""
from .schemas.review import (
    ReviewTier, ReviewPriority, ReviewStatus, EscalationReason,
    CasePackage, ReviewAction, ReviewDecision, ReviewCase,
    ReviewerProfile, ReviewerSkill,
)
from .schemas.audit import ReviewAuditEvent, ReviewAuditEventType, AuditDiffResult
from .schemas.notifications import (
    Notification, NotificationKind, NotificationChannel, NotificationPriority,
)

from .escalation.escalation_engine import EscalationEngine, EscalationDecision
from .review_queue.queue import ReviewQueue, QueueFilter
from .review_queue.sla_tracker import SLATracker
from .case_builder.case_builder import CaseBuilder
from .assignments.assignment_engine import AssignmentEngine, AssignmentStrategy
from .audit.audit_writer import ReviewAuditWriter
from .audit.audit_viewer import ReviewAuditViewer
from .notifications.notification_dispatcher import NotificationDispatcher
from .notifications.templates import render_notification

__all__ = [
    # Schemas
    "ReviewTier", "ReviewPriority", "ReviewStatus", "EscalationReason",
    "CasePackage", "ReviewAction", "ReviewDecision", "ReviewCase",
    "ReviewerProfile", "ReviewerSkill",
    "ReviewAuditEvent", "ReviewAuditEventType", "AuditDiffResult",
    "Notification", "NotificationKind", "NotificationChannel", "NotificationPriority",
    # Modules
    "EscalationEngine", "EscalationDecision",
    "ReviewQueue", "QueueFilter", "SLATracker",
    "CaseBuilder",
    "AssignmentEngine", "AssignmentStrategy",
    "ReviewAuditWriter", "ReviewAuditViewer",
    "NotificationDispatcher", "render_notification",
]
