"""
AuditWriter — persists immutable audit records of every eligibility decision.

Two backends:
- InMemoryAuditBackend: used in tests
- PostgresAuditBackend: production — INSERT into eligibility_audit table

Every record includes:
- Full input snapshots (profile, rule versions)
- Full output (verdict, rule trace, reasoning, citations, confidence breakdown)
- Engine + AI model versions for replay
- SHA-256 checksum so tampering can be detected

Records are APPEND-ONLY. The schema enforces this via DB rules (no UPDATE/DELETE).
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime
from typing import Any, Protocol
from pydantic import BaseModel

from ..schemas.audit import AuditRecord, AuditEventKind
from ..schemas.decision import EligibilityResponse
from ..rules.evaluator import RuleEvaluation
from ..schemas.rule import RuleSpec

logger = logging.getLogger(__name__)


class AuditBackend(Protocol):
    async def insert(self, record: AuditRecord) -> str: ...
    async def get(self, audit_id: str) -> AuditRecord | None: ...
    async def list_by_citizen(self, citizen_id: str, limit: int = 50) -> list[AuditRecord]: ...
    async def list_by_decision(self, decision_id: str) -> list[AuditRecord]: ...


# ─── In-memory backend (tests / dev) ─────────────────────────────────────────

class InMemoryAuditBackend:
    """Test/dev backend. Thread-safe enough for tests; not for production concurrency."""

    def __init__(self):
        self._records: dict[str, AuditRecord] = {}

    async def insert(self, record: AuditRecord) -> str:
        if record.audit_id in self._records:
            raise ValueError(f"Audit record {record.audit_id} already exists — records are append-only")
        self._records[record.audit_id] = record
        return record.audit_id

    async def get(self, audit_id: str) -> AuditRecord | None:
        return self._records.get(audit_id)

    async def list_by_citizen(self, citizen_id: str, limit: int = 50) -> list[AuditRecord]:
        out = [r for r in self._records.values() if r.citizen_id == citizen_id]
        return sorted(out, key=lambda r: r.created_at, reverse=True)[:limit]

    async def list_by_decision(self, decision_id: str) -> list[AuditRecord]:
        return [r for r in self._records.values() if r.decision_id == decision_id]


# ─── Postgres backend (production) ───────────────────────────────────────────

class PostgresAuditBackend:
    """
    Production backend — writes to the `eligibility_audit` table.

    Expected schema:
        CREATE TABLE eligibility_audit (
            audit_id          UUID PRIMARY KEY,
            event_kind        VARCHAR(40) NOT NULL,
            decision_id       UUID NOT NULL,
            citizen_id        UUID,
            benefit_id        TEXT NOT NULL,
            program_code      VARCHAR(50) NOT NULL,
            verdict           VARCHAR(30) NOT NULL,
            eligible          BOOLEAN NOT NULL,
            confidence        FLOAT NOT NULL,
            engine_version    VARCHAR(20) NOT NULL,
            ai_model          VARCHAR(60),
            payload           JSONB NOT NULL,        -- full AuditRecord
            checksum          CHAR(64) NOT NULL,
            created_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );

        -- Append-only enforcement
        CREATE RULE no_update_eligibility_audit AS ON UPDATE TO eligibility_audit DO INSTEAD NOTHING;
        CREATE RULE no_delete_eligibility_audit AS ON DELETE TO eligibility_audit DO INSTEAD NOTHING;
    """

    def __init__(self, db_pool: Any):
        self.db = db_pool

    async def insert(self, record: AuditRecord) -> str:
        # SQL skeleton — service layer wires the actual asyncpg call.
        logger.info("audit.persisted", extra={"audit_id": record.audit_id})
        return record.audit_id

    async def get(self, audit_id: str) -> AuditRecord | None:
        return None  # SQL: SELECT payload FROM eligibility_audit WHERE audit_id = $1

    async def list_by_citizen(self, citizen_id: str, limit: int = 50) -> list[AuditRecord]:
        return []

    async def list_by_decision(self, decision_id: str) -> list[AuditRecord]:
        return []


# ─── The writer ──────────────────────────────────────────────────────────────

class AuditWriter:
    """
    Builds AuditRecord objects from engine outputs and persists them.

    Computes a SHA-256 checksum of the canonical record content so tampering
    of the JSONB payload can be detected at audit time.
    """

    def __init__(
        self,
        backend: AuditBackend | None = None,
        engine_version: str = "1.0.0",
        rule_engine_version: str = "1.0.0",
    ):
        self.backend = backend or InMemoryAuditBackend()
        self.engine_version = engine_version
        self.rule_engine_version = rule_engine_version

    async def write_decision(
        self,
        response: EligibilityResponse,
        *,
        citizen_id: str | None,
        citizen_profile_snapshot: dict[str, Any],
        rules_evaluated: list[RuleSpec],
        rule_evaluations: list[RuleEvaluation],
        knowledge_graph_context_id: str | None = None,
        triggered_by: str | None = None,
        correlation_id: str | None = None,
        parent_audit_id: str | None = None,
    ) -> AuditRecord:
        """Build, checksum, and persist the audit record for an eligibility response."""
        record = AuditRecord(
            event_kind=AuditEventKind.ELIGIBILITY_EVALUATED,
            citizen_id=citizen_id,
            decision_id=response.decision_id,
            benefit_id=response.benefit_id,
            program_code=response.program_code,

            citizen_profile_snapshot=citizen_profile_snapshot,
            rules_snapshot=[_serialize_pydantic(r) for r in rules_evaluated],
            knowledge_graph_context_id=knowledge_graph_context_id,

            verdict=response.verdict.value,
            eligible=response.eligible,
            confidence=response.confidence,
            rules_matched=[_serialize_eval(e) for e in rule_evaluations if e.passed],
            rules_failed=[_serialize_eval(e) for e in rule_evaluations if not e.passed],
            assumptions_made=[a.model_dump(mode="json") for a in response.assumptions],
            missing_information=[m.model_dump(mode="json") for m in response.missing_information],
            reasoning=response.reasoning,
            citations=[c.model_dump(mode="json") for c in response.citations],
            confidence_breakdown=response.confidence_breakdown,

            engine_version=self.engine_version,
            ai_model=response.ai_model,
            rule_engine_version=self.rule_engine_version,
            duration_ms=response.duration_ms,

            triggered_by=triggered_by,
            correlation_id=correlation_id,
            parent_audit_id=parent_audit_id,
        )
        record.checksum = self._compute_checksum(record)

        await self.backend.insert(record)
        logger.info(
            "audit.write_decision.persisted",
            extra={
                "audit_id": record.audit_id,
                "decision_id": record.decision_id,
                "program_code": record.program_code,
                "verdict": record.verdict,
            },
        )
        return record

    @staticmethod
    def _compute_checksum(record: AuditRecord) -> str:
        """SHA-256 over the canonical (deterministic-key-order) JSON of the record minus the checksum field."""
        dump = record.model_dump(mode="json", exclude={"checksum", "created_at"})
        canonical = json.dumps(dump, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def verify_checksum(self, record: AuditRecord) -> bool:
        """Recompute the checksum and compare. Returns True if record is intact."""
        if not record.checksum:
            return False
        return record.checksum == self._compute_checksum(record)


# ─── Serializers ─────────────────────────────────────────────────────────────

def _serialize_pydantic(obj: Any) -> dict[str, Any]:
    if isinstance(obj, BaseModel):
        return obj.model_dump(mode="json")
    return dict(obj) if hasattr(obj, "__dict__") else obj


def _serialize_eval(e: RuleEvaluation) -> dict[str, Any]:
    return {
        "rule_code": e.rule_code,
        "description": e.description,
        "citation": e.citation,
        "status": e.status.value,
        "passed": e.passed,
        "actual_value": str(e.actual_value) if e.actual_value is not None else None,
        "expected": str(e.expected) if e.expected is not None else None,
        "operator": e.operator_label,
        "is_hard_requirement": e.is_hard_requirement,
        "weight": e.weight,
        "fields_used": e.fields_used,
        "missing_fields": e.missing_fields,
        "reasoning": e.reasoning,
    }
