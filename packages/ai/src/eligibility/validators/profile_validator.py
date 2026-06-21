"""
Profile Validator — runs BEFORE rule evaluation.

Responsibilities:
1. Detect internal contradictions in the citizen profile.
2. Identify fields within 5% of a hard threshold (borderline values).
3. Identify defaulted/assumed values the engine had to inject.
4. Flag fields whose extraction confidence is low.

These signals feed into:
- ConfidenceScorer (penalties)
- LLMReasoner (assumptions section)
- EscalationAgent (decision to route to human)
"""
from __future__ import annotations

import logging
from typing import Any
from pydantic import BaseModel, Field

from ..rules.field_access import get_field_value
from ..schemas.decision import Assumption, MissingField

logger = logging.getLogger(__name__)


class ContradictionFinding(BaseModel):
    """A specific contradiction detected in the profile."""
    description: str
    fields_involved: list[str]
    severity: str = Field("warning", description="warning | blocking")


class BorderlineFinding(BaseModel):
    """A field value within 5% of a hard threshold."""
    field: str
    actual: float
    threshold: float
    distance_pct: float = Field(..., description="How close (0.0 = on threshold, 0.05 = at edge of 5% buffer)")
    rule_code: str | None = None


class ProfileValidationResult(BaseModel):
    """Output of ProfileValidator.validate()."""
    is_valid: bool
    contradictions: list[ContradictionFinding] = Field(default_factory=list)
    borderlines: list[BorderlineFinding] = Field(default_factory=list)
    low_confidence_fields: list[str] = Field(default_factory=list)
    assumptions_needed: list[Assumption] = Field(default_factory=list)
    missing_required_fields: list[MissingField] = Field(default_factory=list)


# ─── Default assumptions ─────────────────────────────────────────────────────

DEFAULT_ASSUMPTIONS: dict[str, dict[str, Any]] = {
    "is_disabled":   {"value": False, "reason": "Not mentioned in conversation; defaulted to False."},
    "is_veteran":    {"value": False, "reason": "Not mentioned in conversation; defaulted to False."},
    "is_pregnant":   {"value": False, "reason": "Not mentioned in conversation; defaulted to False."},
    "is_student":    {"value": False, "reason": "Not mentioned in conversation; defaulted to False."},
    "asset_value":   {"value": 0.0,   "reason": "Assets not mentioned; assumed below all thresholds."},
}

LOW_CONFIDENCE_THRESHOLD = 0.70
BORDERLINE_BUFFER_PCT    = 0.05


class ProfileValidator:
    """
    Validates a citizen profile before rule evaluation.

    Stateless and pure — produces a structured report. Does NOT mutate the profile.
    """

    def __init__(
        self,
        low_confidence_threshold: float = LOW_CONFIDENCE_THRESHOLD,
        borderline_buffer_pct: float = BORDERLINE_BUFFER_PCT,
    ):
        self.low_confidence_threshold = low_confidence_threshold
        self.borderline_buffer_pct = borderline_buffer_pct

    def validate(
        self,
        profile: Any,
        *,
        rules_to_evaluate: list[Any] | None = None,
        thresholds_by_field: dict[str, tuple[float, str]] | None = None,
    ) -> ProfileValidationResult:
        """
        Run all validation passes.

        Args:
            profile: The citizen profile (Pydantic model).
            rules_to_evaluate: Optional — used to identify which fields are required.
            thresholds_by_field: Optional map of {field_name: (threshold, rule_code)} —
                                 used for borderline detection.
        """
        contradictions = self._detect_contradictions(profile)
        borderlines = self._detect_borderlines(profile, thresholds_by_field or {})
        low_conf = self._detect_low_confidence_fields(profile)
        assumptions = self._suggest_assumptions(profile)
        missing = self._detect_missing_required(profile, rules_to_evaluate or [])

        # is_valid means: no blocking contradictions, no missing-blocking-fields
        has_blocking_contradiction = any(c.severity == "blocking" for c in contradictions)
        has_blocking_missing = any(m.blocking for m in missing)

        return ProfileValidationResult(
            is_valid=not has_blocking_contradiction and not has_blocking_missing,
            contradictions=contradictions,
            borderlines=borderlines,
            low_confidence_fields=low_conf,
            assumptions_needed=assumptions,
            missing_required_fields=missing,
        )

    # ─── Contradiction detection ─────────────────────────────────────────────

    def _detect_contradictions(self, profile: Any) -> list[ContradictionFinding]:
        findings: list[ContradictionFinding] = []

        # Already-detected contradictions on the profile (from intake validation)
        existing = getattr(profile, "detected_contradictions", None) or []
        for c in existing:
            findings.append(ContradictionFinding(
                description=c, fields_involved=[], severity="warning",
            ))

        # household_size vs. number_of_children
        hs = get_field_value(profile, "household_size")
        nc = get_field_value(profile, "number_of_children")
        if hs is not None and nc is not None and nc >= hs:
            findings.append(ContradictionFinding(
                description=f"number_of_children ({nc}) ≥ household_size ({hs}) — no adults?",
                fields_involved=["household_size", "number_of_children"],
                severity="warning",
            ))

        # annual_income vs. monthly_income (>15% discrepancy)
        ai = get_field_value(profile, "annual_income")
        mi = get_field_value(profile, "monthly_income")
        if ai is not None and mi is not None and ai > 0:
            implied = mi * 12
            if abs(ai - implied) > ai * 0.15:
                findings.append(ContradictionFinding(
                    description=(
                        f"annual_income (${ai:,.0f}) and monthly_income×12 (${implied:,.0f}) "
                        f"differ by more than 15%."
                    ),
                    fields_involved=["annual_income", "monthly_income"],
                    severity="warning",
                ))

        # is_veteran=True but age < 17
        is_vet = get_field_value(profile, "is_veteran")
        age = get_field_value(profile, "age")
        if is_vet is True and age is not None and age < 17:
            findings.append(ContradictionFinding(
                description=f"is_veteran=True but age={age} (minimum US military age is 17)",
                fields_involved=["is_veteran", "age"],
                severity="blocking",
            ))

        # employed but income=0
        income_type = get_field_value(profile, "income_type")
        if income_type == "employed" and ai == 0:
            findings.append(ContradictionFinding(
                description="income_type=employed but annual_income=0",
                fields_involved=["income_type", "annual_income"],
                severity="warning",
            ))

        # pregnant=True but male
        is_preg = get_field_value(profile, "is_pregnant")
        gender = get_field_value(profile, "gender")
        if is_preg is True and gender == "male":
            findings.append(ContradictionFinding(
                description="is_pregnant=True with gender=male",
                fields_involved=["is_pregnant", "gender"],
                severity="warning",
            ))

        return findings

    # ─── Borderline detection ────────────────────────────────────────────────

    def _detect_borderlines(
        self,
        profile: Any,
        thresholds_by_field: dict[str, tuple[float, str]],
    ) -> list[BorderlineFinding]:
        findings: list[BorderlineFinding] = []
        for field, (threshold, rule_code) in thresholds_by_field.items():
            value = get_field_value(profile, field)
            if value is None or not isinstance(value, (int, float)) or threshold == 0:
                continue
            distance = abs(value - threshold) / threshold
            if distance <= self.borderline_buffer_pct:
                findings.append(BorderlineFinding(
                    field=field, actual=float(value), threshold=float(threshold),
                    distance_pct=round(distance, 4), rule_code=rule_code,
                ))
        return findings

    # ─── Low-confidence field detection ──────────────────────────────────────

    def _detect_low_confidence_fields(self, profile: Any) -> list[str]:
        field_conf = getattr(profile, "field_confidences", None) or {}
        return sorted([
            f for f, c in field_conf.items()
            if isinstance(c, (int, float)) and c < self.low_confidence_threshold
        ])

    # ─── Assumption suggestion ───────────────────────────────────────────────

    def _suggest_assumptions(self, profile: Any) -> list[Assumption]:
        assumptions: list[Assumption] = []
        for field, default in DEFAULT_ASSUMPTIONS.items():
            current = get_field_value(profile, field)
            if current is None:
                assumptions.append(Assumption(
                    field=field,
                    assumed_value=default["value"],
                    reason=default["reason"],
                    affects_rules=[],
                    confidence_impact=0.05,
                ))
        return assumptions

    # ─── Missing required field detection ────────────────────────────────────

    def _detect_missing_required(self, profile: Any, rules: list[Any]) -> list[MissingField]:
        from ..schemas.rule import RuleSpec, RuleLeaf, RuleGroup

        def collect_fields(node: Any, acc: dict[str, bool]) -> None:
            if isinstance(node, RuleLeaf):
                acc[node.field] = acc.get(node.field, False) or node.is_hard_requirement
            elif isinstance(node, RuleGroup):
                for child in node.children:
                    collect_fields(child, acc)

        required_fields: dict[str, bool] = {}
        for rule in rules:
            if isinstance(rule, RuleSpec):
                collect_fields(rule.expression, required_fields)

        missing: list[MissingField] = []
        for field, is_hard in required_fields.items():
            if get_field_value(profile, field) is None and field not in DEFAULT_ASSUMPTIONS:
                missing.append(MissingField(
                    field=field,
                    why_needed=f"Required to evaluate eligibility rules using {field}.",
                    blocking=is_hard,
                    rules_affected=[
                        r.rule_code for r in rules
                        if isinstance(r, RuleSpec) and self._rule_uses_field(r, field)
                    ],
                    suggested_question=f"Could you tell me about your {field.replace('_', ' ')}?",
                ))
        return missing

    @staticmethod
    def _rule_uses_field(rule: Any, field: str) -> bool:
        from ..schemas.rule import RuleLeaf, RuleGroup
        def walk(node: Any) -> bool:
            if isinstance(node, RuleLeaf):
                return node.field == field
            if isinstance(node, RuleGroup):
                return any(walk(c) for c in node.children)
            return False
        return walk(rule.expression)
