"""Audit schemas — immutable record of every eligibility decision."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
import uuid


class AuditEventKind(str, Enum):
    """The kind of audit record being written."""
    ELIGIBILITY_EVALUATED = "eligibility_evaluated"
    RULE_EVALUATED        = "rule_evaluated"
    ASSUMPTION_MADE       = "assumption_made"
    HUMAN_OVERRIDE        = "human_override"
    PROFILE_SNAPSHOT      = "profile_snapshot"


class AuditRecord(BaseModel):
    """
    Immutable, replayable record of an eligibility decision.

    Designed so that 6 months from now a case worker, auditor, or the citizen
    themselves can reconstruct exactly what the AI saw, what rules ran,
    what it decided, and why.
    """
    audit_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_kind: AuditEventKind = AuditEventKind.ELIGIBILITY_EVALUATED

    # Subject
    citizen_id: str | None = None
    decision_id: str
    benefit_id: str
    program_code: str

    # Snapshot of inputs (so we can replay)
    citizen_profile_snapshot: dict[str, Any] = Field(default_factory=dict)
    rules_snapshot: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Full RuleSpec for each rule evaluated, including version",
    )
    knowledge_graph_context_id: str | None = None

    # Outputs
    verdict: str
    eligible: bool
    confidence: float
    rules_matched: list[dict[str, Any]] = Field(default_factory=list)
    rules_failed: list[dict[str, Any]] = Field(default_factory=list)
    assumptions_made: list[dict[str, Any]] = Field(default_factory=list)
    missing_information: list[dict[str, Any]] = Field(default_factory=list)
    reasoning: str
    citations: list[dict[str, Any]] = Field(default_factory=list)
    confidence_breakdown: dict[str, Any] = Field(default_factory=dict)

    # Versions for replay
    engine_version: str = "1.0.0"
    ai_model: str | None = None
    rule_engine_version: str = "1.0.0"

    # Performance
    duration_ms: int | None = None

    # Provenance
    triggered_by: str | None = Field(None, description="orchestrator | direct_api | recheck | escalation_review")
    correlation_id: str | None = None
    parent_audit_id: str | None = Field(None, description="If this is a re-evaluation, the prior audit")

    # Immutability
    created_at: datetime = Field(default_factory=datetime.utcnow)
    checksum: str | None = Field(None, description="SHA-256 of the canonical record content")
