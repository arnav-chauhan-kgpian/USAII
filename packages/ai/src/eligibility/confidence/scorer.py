"""
Confidence Scorer — multi-factor confidence calculation.

Six factors combine into a calibrated [0, 1] score:

  1. Profile completeness    — % of relevant fields populated
  2. Rule coverage           — % of rules cleanly evaluated (vs. indeterminate)
  3. Evidence quality        — extraction confidence on the fields used
  4. Conflict penalty        — contradictions detected in profile
  5. Borderline penalty      — values within 5% of a hard threshold
  6. LLM uncertainty         — reasoner's self-reported confidence

Reference tiers:
    ≥0.85  → high (auto-approve range)
    0.60-0.85 → medium (soft review)
    <0.60   → low (must escalate)

Scoring is deterministic, explainable, and reproducible. All weights and factors
are exposed in the breakdown so a case worker can see why a score was what it was.
"""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field

from ..schemas.confidence import ConfidenceBreakdown, ConfidenceFactor
from ..rules.evaluator import RuleEvaluation, EvalStatus


class ConfidenceWeights(BaseModel):
    """Tunable weights — defaults validated against the engine test suite."""
    profile_completeness: float = 0.25
    rule_coverage:        float = 0.30
    evidence_quality:     float = 0.20
    llm_certainty:        float = 0.15
    hard_requirement_clear: float = 0.10

    # Penalties (subtracted from final)
    contradiction_penalty_per: float = 0.10
    borderline_penalty_per:    float = 0.05
    assumption_penalty_per:    float = 0.05
    max_contradictions: int = 3
    max_borderlines: int = 3

    high_threshold:   float = 0.85
    medium_threshold: float = 0.60


# ─── Field relevance map ─────────────────────────────────────────────────────

# Fields that are relevant to most eligibility decisions
RELEVANT_PROFILE_FIELDS = [
    "state_of_residence", "household_size", "annual_income", "income_type",
    "citizenship_status", "age", "is_disabled", "is_veteran", "is_pregnant",
    "housing_status", "marital_status", "number_of_children",
]


class ConfidenceScorer:
    """Deterministic, explainable multi-factor confidence scorer."""

    def __init__(self, weights: ConfidenceWeights | None = None):
        self.weights = weights or ConfidenceWeights()

    def score(
        self,
        rule_evaluations: list[RuleEvaluation],
        citizen_profile: Any,
        *,
        contradictions: list[str] | None = None,
        borderline_field_thresholds: list[tuple[str, float, float]] | None = None,
        assumptions_used: list[str] | None = None,
        llm_self_reported_confidence: float | None = None,
        relevant_fields: list[str] | None = None,
    ) -> ConfidenceBreakdown:
        """
        Compute a confidence score.

        Args:
            rule_evaluations: Results of running rules against the profile.
            citizen_profile: The profile (Pydantic model or dict).
            contradictions: List of contradiction descriptions detected in profile.
            borderline_field_thresholds: [(field_name, actual, threshold)] — values
                                         within 5% of hard threshold.
            assumptions_used: List of fields where a default/assumption was used.
            llm_self_reported_confidence: Reasoner's confidence in its own narrative.
            relevant_fields: Override which fields count for completeness.
        """
        factors: list[ConfidenceFactor] = []
        penalties: list[ConfidenceFactor] = []

        # ─── Factor 1: Profile completeness ──────────────────────────────────
        rel = relevant_fields or RELEVANT_PROFILE_FIELDS
        filled = sum(1 for f in rel if _is_present(citizen_profile, f))
        completeness = filled / len(rel) if rel else 1.0
        factors.append(ConfidenceFactor(
            name="profile_completeness", score=completeness,
            weight=self.weights.profile_completeness,
            weighted_contribution=completeness * self.weights.profile_completeness,
            explanation=f"{filled}/{len(rel)} relevant profile fields populated.",
        ))

        # ─── Factor 2: Rule coverage ─────────────────────────────────────────
        coverage = self._compute_rule_coverage(rule_evaluations)
        factors.append(ConfidenceFactor(
            name="rule_coverage", score=coverage,
            weight=self.weights.rule_coverage,
            weighted_contribution=coverage * self.weights.rule_coverage,
            explanation=(
                f"{sum(1 for r in rule_evaluations if r.status != EvalStatus.INDETERMINATE)}/"
                f"{len(rule_evaluations)} rules cleanly evaluated."
            ),
        ))

        # ─── Factor 3: Evidence quality ──────────────────────────────────────
        evidence = self._compute_evidence_quality(rule_evaluations, citizen_profile)
        factors.append(ConfidenceFactor(
            name="evidence_quality", score=evidence,
            weight=self.weights.evidence_quality,
            weighted_contribution=evidence * self.weights.evidence_quality,
            explanation="Extraction confidence on fields used by the matched rules.",
        ))

        # ─── Factor 4: Hard requirement clarity ──────────────────────────────
        clear_hard = self._compute_hard_clarity(rule_evaluations)
        factors.append(ConfidenceFactor(
            name="hard_requirement_clear", score=clear_hard,
            weight=self.weights.hard_requirement_clear,
            weighted_contribution=clear_hard * self.weights.hard_requirement_clear,
            explanation="All hard requirements have clear pass/fail (not indeterminate).",
        ))

        # ─── Factor 5: LLM self-reported certainty ───────────────────────────
        llm_score = llm_self_reported_confidence if llm_self_reported_confidence is not None else 0.85
        factors.append(ConfidenceFactor(
            name="llm_certainty", score=llm_score,
            weight=self.weights.llm_certainty,
            weighted_contribution=llm_score * self.weights.llm_certainty,
            explanation=(
                "Reasoner's self-reported confidence in its narrative."
                if llm_self_reported_confidence is not None
                else "Default (no reasoner consulted)."
            ),
        ))

        base_score = sum(f.weighted_contribution for f in factors)

        # ─── Penalties ───────────────────────────────────────────────────────
        contradictions = contradictions or []
        borderlines = borderline_field_thresholds or []
        assumptions_used = assumptions_used or []

        contradiction_penalty = min(
            len(contradictions), self.weights.max_contradictions
        ) * self.weights.contradiction_penalty_per
        if contradiction_penalty > 0:
            penalties.append(ConfidenceFactor(
                name="contradiction_penalty", score=0.0,
                weight=contradiction_penalty,
                weighted_contribution=-contradiction_penalty,
                explanation=f"{len(contradictions)} contradiction(s) detected: {contradictions[:3]}",
                is_penalty=True,
            ))

        borderline_penalty = min(
            len(borderlines), self.weights.max_borderlines
        ) * self.weights.borderline_penalty_per
        if borderline_penalty > 0:
            penalties.append(ConfidenceFactor(
                name="borderline_penalty", score=0.0,
                weight=borderline_penalty,
                weighted_contribution=-borderline_penalty,
                explanation=f"{len(borderlines)} field(s) within 5% of a hard threshold.",
                is_penalty=True,
            ))

        assumption_penalty = len(assumptions_used) * self.weights.assumption_penalty_per
        if assumption_penalty > 0:
            penalties.append(ConfidenceFactor(
                name="assumption_penalty", score=0.0,
                weight=assumption_penalty,
                weighted_contribution=-assumption_penalty,
                explanation=f"{len(assumptions_used)} assumption(s) used due to missing data.",
                is_penalty=True,
            ))

        overall = max(0.0, min(1.0, base_score - contradiction_penalty - borderline_penalty - assumption_penalty))

        # ─── Classification ──────────────────────────────────────────────────
        if overall >= self.weights.high_threshold:
            tier = "high"
            requires_review = False
        elif overall >= self.weights.medium_threshold:
            tier = "medium"
            requires_review = False
        else:
            tier = "low"
            requires_review = True

        # ─── Why-not-higher narrative ────────────────────────────────────────
        why_not = None
        if overall < self.weights.high_threshold:
            reasons: list[str] = []
            for f in factors:
                if f.score < 0.7:
                    reasons.append(f"{f.name}: {f.score:.0%} ({f.explanation})")
            for p in penalties:
                reasons.append(p.explanation or p.name)
            why_not = " · ".join(reasons[:4]) if reasons else None

        return ConfidenceBreakdown(
            overall=round(overall, 4),
            factors=factors,
            penalties=penalties,
            tier=tier,
            requires_review=requires_review,
            why_not_higher=why_not,
        )

    # ─── Sub-scorers ─────────────────────────────────────────────────────────

    @staticmethod
    def _compute_rule_coverage(evals: list[RuleEvaluation]) -> float:
        if not evals:
            return 1.0
        cleanly_evaluated = sum(1 for e in evals if e.status != EvalStatus.INDETERMINATE)
        return cleanly_evaluated / len(evals)

    @staticmethod
    def _compute_evidence_quality(evals: list[RuleEvaluation], profile: Any) -> float:
        """
        Mean extraction confidence on fields used by passing rules.

        Profile may expose a `field_confidences: dict[str, float]` map; fall back to 1.0
        when the profile doesn't track field-level confidence.
        """
        all_fields_used: set[str] = set()
        for e in evals:
            all_fields_used.update(e.fields_used)
        if not all_fields_used:
            return 1.0

        confidences: dict[str, float] = {}
        field_confidences = getattr(profile, "field_confidences", None) or {}
        for f in all_fields_used:
            confidences[f] = field_confidences.get(f, getattr(profile, "confidence_score", 0.95))

        return sum(confidences.values()) / max(len(confidences), 1)

    @staticmethod
    def _compute_hard_clarity(evals: list[RuleEvaluation]) -> float:
        hard = [e for e in evals if e.is_hard_requirement]
        if not hard:
            return 1.0
        clear = sum(1 for e in hard if e.status != EvalStatus.INDETERMINATE)
        return clear / len(hard)


def _is_present(profile: Any, field: str) -> bool:
    from ..rules.field_access import get_field_value
    try:
        v = get_field_value(profile, field)
    except Exception:
        return False
    return v is not None and v != ""
