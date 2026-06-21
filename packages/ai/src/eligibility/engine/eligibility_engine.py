"""
EligibilityEngine — the main orchestrator.

Pipeline:
    ProfileValidator     → contradictions, borderlines, assumptions, missing fields
        ↓
    RuleEvaluator        → deterministic pass/fail per rule
        ↓
    Verdict resolution   → ELIGIBLE | PARTIALLY_ELIGIBLE | INELIGIBLE | INSUFFICIENT_DATA
        ↓
    ConfidenceScorer     → multi-factor score + breakdown
        ↓
    LLMReasoner          → human-readable explanation
        ↓
    AuditWriter          → immutable record
        ↓
    EligibilityResponse  → returned to caller

The LLM is consulted ONLY for narrative — never to make the decision.
That separation makes every output explainable AND deterministic.
"""
from __future__ import annotations

import logging
import time
from typing import Any
from pydantic import BaseModel, Field

from ..rules.evaluator import RuleEvaluator, EvaluationContext, RuleEvaluation, EvalStatus
from ..rules.expressions import ExpressionEngine
from ..rules.parser import RuleParser
from ..confidence.scorer import ConfidenceScorer, ConfidenceWeights
from ..reasoning.reasoner import LLMReasoner
from ..audit.writer import AuditWriter
from ..validators.profile_validator import ProfileValidator, ProfileValidationResult
from ..schemas.decision import (
    EligibilityResponse, EligibilityVerdict, RuleHit, MissingField,
    Assumption, Citation,
)
from ..schemas.rule import RuleSpec

logger = logging.getLogger(__name__)


class EngineConfig(BaseModel):
    """Runtime configuration for the engine."""
    engine_version: str = "1.0.0"
    rule_engine_version: str = "1.0.0"

    # Confidence thresholds
    confidence_weights: ConfidenceWeights = Field(default_factory=ConfidenceWeights)

    # Behaviour
    use_llm_reasoning: bool = True
    auto_escalate_threshold: float = 0.60
    soft_review_threshold: float = 0.85

    # Audit
    write_audit_record: bool = True

    # AI
    ai_model: str = "gpt-4.1"


class EligibilityEngine:
    """
    Production-quality explainable eligibility engine.

    Usage:
        engine = EligibilityEngine()
        response = await engine.evaluate(
            citizen_profile=profile,
            program_code="SNAP",
            program_name="Supplemental Nutrition Assistance Program",
            benefit_id="benefit_snap",
            rules=snap_rules,
            citizen_id="c_42",
        )
        print(response.verdict, response.confidence, response.reasoning)
    """

    def __init__(
        self,
        *,
        config: EngineConfig | None = None,
        evaluator: RuleEvaluator | None = None,
        scorer: ConfidenceScorer | None = None,
        reasoner: LLMReasoner | None = None,
        audit_writer: AuditWriter | None = None,
        validator: ProfileValidator | None = None,
        rule_parser: RuleParser | None = None,
    ):
        self.config = config or EngineConfig()
        self.evaluator = evaluator or RuleEvaluator(ExpressionEngine())
        self.scorer = scorer or ConfidenceScorer(self.config.confidence_weights)
        self.reasoner = reasoner if reasoner is not None else (
            LLMReasoner(model=self.config.ai_model) if self.config.use_llm_reasoning else None
        )
        self.audit_writer = audit_writer or AuditWriter(
            engine_version=self.config.engine_version,
            rule_engine_version=self.config.rule_engine_version,
        )
        self.validator = validator or ProfileValidator()
        self.parser = rule_parser or RuleParser()

    # ─── Main entry point ────────────────────────────────────────────────────

    async def evaluate(
        self,
        *,
        citizen_profile: Any,
        program_code: str,
        benefit_id: str,
        rules: list[RuleSpec],
        program_name: str | None = None,
        citizen_id: str | None = None,
        evaluation_context: EvaluationContext | None = None,
        triggered_by: str | None = None,
        correlation_id: str | None = None,
    ) -> EligibilityResponse:
        """Run the full pipeline and return a structured EligibilityResponse."""
        start = time.monotonic()

        # ─── Stage 1: Validate profile ───────────────────────────────────────
        validation = self.validator.validate(
            citizen_profile,
            rules_to_evaluate=rules,
            thresholds_by_field=self._extract_thresholds(rules),
        )

        # ─── Stage 2: Build evaluation context ───────────────────────────────
        ctx = evaluation_context or EvaluationContext(citizen_profile=citizen_profile)

        # ─── Stage 3: Evaluate rules ─────────────────────────────────────────
        rule_evals = self.evaluator.evaluate_batch(rules, ctx)

        # ─── Stage 4: Resolve verdict ────────────────────────────────────────
        verdict, eligible = self._resolve_verdict(rule_evals, validation)

        # ─── Stage 5: Score confidence ───────────────────────────────────────
        contradiction_descriptions = [c.description for c in validation.contradictions]
        borderline_tuples = [
            (b.field, b.actual, b.threshold) for b in validation.borderlines
        ]
        assumption_fields = [a.field for a in validation.assumptions_needed]

        breakdown = self.scorer.score(
            rule_evals,
            citizen_profile,
            contradictions=contradiction_descriptions,
            borderline_field_thresholds=borderline_tuples,
            assumptions_used=assumption_fields,
            llm_self_reported_confidence=None,
        )

        # ─── Stage 6: LLM reasoning ──────────────────────────────────────────
        reasoning_output = None
        if self.reasoner is not None:
            try:
                reasoning_output = await self.reasoner.explain(
                    verdict=verdict,
                    program_code=program_code,
                    program_name=program_name,
                    rule_evaluations=rule_evals,
                    citizen_profile_summary=self._profile_summary(citizen_profile),
                    missing_information=[m.model_dump(mode="json") for m in validation.missing_required_fields],
                    assumptions=[a.model_dump(mode="json") for a in validation.assumptions_needed],
                    confidence=breakdown.overall,
                )
            except Exception:
                logger.exception("engine.reasoner_failed")

        # Re-score with LLM self-confidence if available
        if reasoning_output is not None:
            breakdown = self.scorer.score(
                rule_evals,
                citizen_profile,
                contradictions=contradiction_descriptions,
                borderline_field_thresholds=borderline_tuples,
                assumptions_used=assumption_fields,
                llm_self_reported_confidence=reasoning_output.narrative_confidence,
            )

        # ─── Stage 7: Build response ─────────────────────────────────────────
        matched, failed = self._split_rule_hits(rule_evals, validation.assumptions_needed)
        citations = self._build_citations(rules, matched + failed)
        duration_ms = int((time.monotonic() - start) * 1000)

        response = EligibilityResponse(
            eligible=eligible,
            verdict=verdict,
            benefit_id=benefit_id,
            program_code=program_code,
            program_name=program_name,

            confidence=breakdown.overall,
            escalation_required=breakdown.requires_review or verdict == EligibilityVerdict.REQUIRES_HUMAN,

            matched_rules=matched,
            failed_rules=failed,
            rules_total=len(rule_evals),

            missing_information=validation.missing_required_fields,
            assumptions=validation.assumptions_needed,

            one_line_summary=(
                reasoning_output.one_line_summary if reasoning_output
                else self._fallback_summary(verdict, program_code)
            ),
            reasoning=(
                reasoning_output.reasoning if reasoning_output
                else self._fallback_reasoning(verdict, program_name or program_code)
            ),
            why_eligible=reasoning_output.why_eligible if reasoning_output else [],
            why_not_eligible=reasoning_output.why_not_eligible if reasoning_output else [],
            suggested_next_steps=reasoning_output.suggested_next_steps if reasoning_output else [],

            citations=citations,
            confidence_breakdown=breakdown.model_dump(mode="json"),

            engine_version=self.config.engine_version,
            ai_model=self.config.ai_model if self.reasoner else None,
            duration_ms=duration_ms,
        )

        # ─── Stage 8: Persist audit record ───────────────────────────────────
        if self.config.write_audit_record:
            try:
                audit = await self.audit_writer.write_decision(
                    response,
                    citizen_id=citizen_id,
                    citizen_profile_snapshot=self._snapshot_profile(citizen_profile),
                    rules_evaluated=rules,
                    rule_evaluations=rule_evals,
                    triggered_by=triggered_by,
                    correlation_id=correlation_id,
                )
                response.audit_record_id = audit.audit_id
            except Exception:
                logger.exception("engine.audit_write_failed")

        return response

    # ─── Verdict resolution ──────────────────────────────────────────────────

    def _resolve_verdict(
        self,
        rule_evals: list[RuleEvaluation],
        validation: ProfileValidationResult,
    ) -> tuple[EligibilityVerdict, bool]:
        """
        Verdict resolution rules:
        - If any hard requirement FAILED with clear data → INELIGIBLE
        - If any hard requirement is INDETERMINATE       → INSUFFICIENT_DATA
        - If any blocking contradiction                  → REQUIRES_HUMAN
        - If all hard PASS and ≥1 soft FAIL              → PARTIALLY_ELIGIBLE
        - If all PASS                                    → ELIGIBLE
        """
        if any(c.severity == "blocking" for c in validation.contradictions):
            return EligibilityVerdict.REQUIRES_HUMAN, False

        hard = [e for e in rule_evals if e.is_hard_requirement]
        soft = [e for e in rule_evals if not e.is_hard_requirement]

        if any(e.status == EvalStatus.FAIL for e in hard):
            return EligibilityVerdict.INELIGIBLE, False

        if any(e.status == EvalStatus.INDETERMINATE for e in hard):
            return EligibilityVerdict.INSUFFICIENT_DATA, False

        # All hard requirements passed
        if any(e.status == EvalStatus.FAIL for e in soft):
            return EligibilityVerdict.PARTIALLY_ELIGIBLE, True

        return EligibilityVerdict.ELIGIBLE, True

    # ─── Rule → RuleHit conversion ───────────────────────────────────────────

    def _split_rule_hits(
        self,
        rule_evals: list[RuleEvaluation],
        assumptions: list[Assumption],
    ) -> tuple[list[RuleHit], list[RuleHit]]:
        assumption_fields = {a.field for a in assumptions}
        matched: list[RuleHit] = []
        failed: list[RuleHit] = []

        for ev in rule_evals:
            used_assumption = bool(set(ev.fields_used) & assumption_fields)
            hit = RuleHit(
                rule_code=ev.rule_code,
                description=ev.description,
                citation=ev.citation,
                passed=ev.passed,
                actual_value=ev.actual_value,
                expected=ev.expected,
                operator=ev.operator_label or "?",
                is_hard_requirement=ev.is_hard_requirement,
                weight=ev.weight,
                reasoning=ev.reasoning,
                fields_used=ev.fields_used,
                used_default_value=False,
                used_assumption=used_assumption,
            )
            (matched if ev.passed else failed).append(hit)

        return matched, failed

    # ─── Citation extraction ─────────────────────────────────────────────────

    @staticmethod
    def _build_citations(rules: list[RuleSpec], hits: list[RuleHit]) -> list[Citation]:
        rule_map = {r.rule_code: r for r in rules}
        citations: list[Citation] = []
        seen: set[str] = set()
        for hit in hits:
            rule = rule_map.get(hit.rule_code)
            if not rule or not rule.citation:
                continue
            key = (rule.rule_code, rule.citation)
            if key in seen:
                continue
            seen.add(key)
            citations.append(Citation(
                rule_code=rule.rule_code,
                citation=rule.citation,
                authority="federal_regulation",
            ))
        return citations

    # ─── Helpers ─────────────────────────────────────────────────────────────

    @staticmethod
    def _extract_thresholds(rules: list[RuleSpec]) -> dict[str, tuple[float, str]]:
        """For borderline detection: find numeric thresholds on hard rules."""
        from ..schemas.rule import RuleLeaf, Operator
        out: dict[str, tuple[float, str]] = {}
        for rule in rules:
            node = rule.expression
            if isinstance(node, RuleLeaf) and rule.is_hard_requirement:
                if node.operator in (Operator.LTE, Operator.GTE, Operator.LT, Operator.GT):
                    if isinstance(node.value, (int, float)):
                        out[node.field] = (float(node.value), rule.rule_code)
        return out

    @staticmethod
    def _profile_summary(profile: Any) -> dict[str, Any]:
        """Compact profile dict for the LLM reasoner (PII-minimal)."""
        from ..rules.field_access import get_field_value
        keys = [
            "state_of_residence", "household_size", "annual_income", "monthly_income",
            "income_type", "citizenship_status", "age", "is_disabled", "is_veteran",
            "is_pregnant", "housing_status", "marital_status", "number_of_children",
        ]
        out: dict[str, Any] = {}
        for k in keys:
            try:
                v = get_field_value(profile, k)
            except Exception:
                v = None
            if v is not None:
                out[k] = v
        return out

    @staticmethod
    def _snapshot_profile(profile: Any) -> dict[str, Any]:
        """Full profile dump for the audit record."""
        if hasattr(profile, "model_dump"):
            return profile.model_dump(mode="json")
        if isinstance(profile, dict):
            return dict(profile)
        return {"raw": str(profile)}

    @staticmethod
    def _fallback_summary(verdict: EligibilityVerdict, program_code: str) -> str:
        return {
            EligibilityVerdict.ELIGIBLE:           f"Likely eligible for {program_code}.",
            EligibilityVerdict.PARTIALLY_ELIGIBLE: f"May qualify for {program_code} pending review.",
            EligibilityVerdict.INELIGIBLE:         f"Does not appear eligible for {program_code}.",
            EligibilityVerdict.INSUFFICIENT_DATA:  f"Need more information to check {program_code}.",
            EligibilityVerdict.REQUIRES_HUMAN:     f"{program_code} eligibility needs human review.",
        }[verdict]

    @staticmethod
    def _fallback_reasoning(verdict: EligibilityVerdict, program_name: str) -> str:
        return {
            EligibilityVerdict.ELIGIBLE: (
                f"Based on the rules we checked, you appear to meet all the hard requirements "
                f"for {program_name}."
            ),
            EligibilityVerdict.PARTIALLY_ELIGIBLE: (
                f"Most requirements for {program_name} are met. A few items need additional "
                f"confirmation before a final determination."
            ),
            EligibilityVerdict.INELIGIBLE: (
                f"At least one requirement for {program_name} isn't met. Other programs may fit better."
            ),
            EligibilityVerdict.INSUFFICIENT_DATA: (
                f"To check eligibility for {program_name}, more information is needed."
            ),
            EligibilityVerdict.REQUIRES_HUMAN: (
                f"This case has details that need a human case worker to review."
            ),
        }[verdict]
