"""
AuditViewer — read-side companion for AuditWriter.

Provides:
- Replay: reproduce the exact decision from the stored snapshots.
- Diff: compare two audit records (e.g. before/after profile update).
- Human-readable rendering for case worker review.
- Tamper detection: verify checksums.
"""
from __future__ import annotations

import logging
from typing import Any
from pydantic import BaseModel, Field

from ..schemas.audit import AuditRecord
from .writer import AuditWriter, AuditBackend, InMemoryAuditBackend

logger = logging.getLogger(__name__)


class AuditDiff(BaseModel):
    """Difference between two audit records."""
    earlier_audit_id: str
    later_audit_id:   str
    verdict_changed: bool
    eligible_changed: bool
    confidence_delta: float
    profile_fields_changed: list[str] = Field(default_factory=list)
    rules_now_passing: list[str] = Field(default_factory=list)
    rules_now_failing: list[str] = Field(default_factory=list)
    new_assumptions:   list[str] = Field(default_factory=list)
    removed_assumptions: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class AuditView(BaseModel):
    """Case-worker-friendly rendering of an audit record."""
    audit_id: str
    decision_id: str
    citizen_id: str | None
    program_code: str
    verdict: str
    eligible: bool
    confidence: float
    headline: str
    profile_summary: dict[str, Any]
    rules_passed_summary: list[str]
    rules_failed_summary: list[str]
    reasoning: str
    citations: list[dict[str, Any]]
    assumptions: list[str]
    missing_information: list[str]
    confidence_breakdown_summary: str | None = None
    engine_version: str
    ai_model: str | None
    created_at: str
    integrity_verified: bool


class AuditViewer:
    """Read-side companion for AuditWriter."""

    def __init__(
        self,
        backend: AuditBackend | None = None,
        writer: AuditWriter | None = None,
    ):
        self.backend = backend or (writer.backend if writer else InMemoryAuditBackend())
        self.writer = writer or AuditWriter(backend=self.backend)

    async def get(self, audit_id: str) -> AuditRecord | None:
        return await self.backend.get(audit_id)

    async def list_for_citizen(self, citizen_id: str, limit: int = 50) -> list[AuditRecord]:
        return await self.backend.list_by_citizen(citizen_id, limit)

    async def render(self, audit_id: str) -> AuditView | None:
        record = await self.backend.get(audit_id)
        if not record:
            return None
        integrity_ok = self.writer.verify_checksum(record)

        profile = record.citizen_profile_snapshot
        return AuditView(
            audit_id=record.audit_id,
            decision_id=record.decision_id,
            citizen_id=record.citizen_id,
            program_code=record.program_code,
            verdict=record.verdict,
            eligible=record.eligible,
            confidence=record.confidence,
            headline=(
                f"{record.program_code}: {record.verdict.upper()} "
                f"(confidence {record.confidence:.0%})"
            ),
            profile_summary={
                k: v for k, v in profile.items()
                if k in (
                    "first_name", "age", "state_of_residence", "household_size",
                    "annual_income", "income_type", "citizenship_status",
                    "is_disabled", "is_veteran", "housing_status",
                )
            },
            rules_passed_summary=[
                f"{r['rule_code']} — {r['description']}" for r in record.rules_matched
            ],
            rules_failed_summary=[
                f"{r['rule_code']} — {r['description']} (actual={r.get('actual_value')}, expected={r.get('expected')})"
                for r in record.rules_failed
            ],
            reasoning=record.reasoning,
            citations=record.citations,
            assumptions=[a.get("field", "?") + ": " + str(a.get("assumed_value")) for a in record.assumptions_made],
            missing_information=[m.get("field", "?") + " — " + m.get("why_needed", "") for m in record.missing_information],
            confidence_breakdown_summary=self._summarize_confidence(record.confidence_breakdown),
            engine_version=record.engine_version,
            ai_model=record.ai_model,
            created_at=record.created_at.isoformat(),
            integrity_verified=integrity_ok,
        )

    async def diff(self, earlier_id: str, later_id: str) -> AuditDiff | None:
        """Diff two audit records — typically the same decision_id over time."""
        earlier = await self.backend.get(earlier_id)
        later = await self.backend.get(later_id)
        if not earlier or not later:
            return None

        earlier_profile = earlier.citizen_profile_snapshot
        later_profile = later.citizen_profile_snapshot
        changed_fields: list[str] = []
        for k in set(earlier_profile.keys()) | set(later_profile.keys()):
            if earlier_profile.get(k) != later_profile.get(k):
                changed_fields.append(k)

        earlier_passed = {r["rule_code"] for r in earlier.rules_matched}
        later_passed   = {r["rule_code"] for r in later.rules_matched}
        now_passing = sorted(later_passed - earlier_passed)
        now_failing = sorted(earlier_passed - later_passed)

        earlier_assumptions = {a.get("field") for a in earlier.assumptions_made}
        later_assumptions   = {a.get("field") for a in later.assumptions_made}

        notes: list[str] = []
        if changed_fields:
            notes.append(f"Profile updated: {len(changed_fields)} field(s)")
        if now_passing:
            notes.append(f"{len(now_passing)} rule(s) now passing")
        if now_failing:
            notes.append(f"{len(now_failing)} rule(s) no longer passing")

        return AuditDiff(
            earlier_audit_id=earlier.audit_id,
            later_audit_id=later.audit_id,
            verdict_changed=earlier.verdict != later.verdict,
            eligible_changed=earlier.eligible != later.eligible,
            confidence_delta=round(later.confidence - earlier.confidence, 4),
            profile_fields_changed=sorted(changed_fields),
            rules_now_passing=now_passing,
            rules_now_failing=now_failing,
            new_assumptions=sorted(later_assumptions - earlier_assumptions - {None}),
            removed_assumptions=sorted(earlier_assumptions - later_assumptions - {None}),
            notes=notes,
        )

    async def replay_inputs(self, audit_id: str) -> dict[str, Any] | None:
        """
        Return the exact inputs needed to replay the engine and reproduce
        the recorded decision. For deterministic verification.
        """
        record = await self.backend.get(audit_id)
        if not record:
            return None
        return {
            "citizen_profile": record.citizen_profile_snapshot,
            "rules": record.rules_snapshot,
            "engine_version": record.engine_version,
            "rule_engine_version": record.rule_engine_version,
            "ai_model": record.ai_model,
            "decision_id": record.decision_id,
        }

    async def verify_integrity(self, audit_id: str) -> bool:
        record = await self.backend.get(audit_id)
        if not record:
            return False
        return self.writer.verify_checksum(record)

    @staticmethod
    def _summarize_confidence(breakdown: dict[str, Any]) -> str | None:
        if not breakdown:
            return None
        overall = breakdown.get("overall")
        tier = breakdown.get("tier")
        why_not = breakdown.get("why_not_higher")
        parts = []
        if overall is not None:
            parts.append(f"{overall:.0%} ({tier})")
        if why_not:
            parts.append(why_not)
        return " — ".join(parts) if parts else None
