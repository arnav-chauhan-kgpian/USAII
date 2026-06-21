"""
Rule adapter — the integration glue between the knowledge-graph seed rules
(`EligibilityRule`) and the eligibility engine's typed expression tree
(`RuleSpec`).

The seed programs (packages/ai/src/knowledge/data/seed) describe each rule as a
structured `EligibilityRule` (income_limit, age_requirement, citizenship list,
…). The engine evaluates `RuleSpec` objects, which are typed `RuleLeaf`/`RuleGroup`
expression trees. This module converts one into the other and supplies the
dynamic Federal-Poverty-Level thresholds that income rules reference.

This is the piece that was never written in the original scaffold; it is what
makes the real engine runnable end-to-end against the seeded programs.
"""
from __future__ import annotations

from typing import Any, Callable

import bootstrap  # noqa: F401  (ensures engine importable)
from eligibility.schemas.rule import (
    RuleSpec,
    RuleLeaf,
    RuleGroup,
    Operator,
    LogicalOp,
)

# ─── Federal Poverty Level (2024, 48 contiguous states) ──────────────────────

_FPL_BASE = 15_060.0       # household of 1
_FPL_PER_PERSON = 5_380.0  # each additional member


def fpl_annual(household_size: int | None) -> float:
    """Annual Federal Poverty Level for a household of the given size."""
    n = household_size or 1
    n = max(1, int(n))
    return _FPL_BASE + _FPL_PER_PERSON * (n - 1)


# Standard SNAP-style earned-income deduction applied to "net income" tests.
# Net income ≈ 80% of gross after the 20% earned-income deduction, so a gross
# figure passes a net test whenever gross ≤ threshold / 0.8.
_NET_DEDUCTION_FACTOR = 0.80


def build_dynamic_thresholds(household_size: int | None) -> dict[str, Callable[..., float]]:
    """Kept for compatibility; income thresholds are now resolved at build time."""
    base = fpl_annual(household_size)
    # engine calls these as fn(ctx) — ignore the positional arg.
    return {"fpl_annual": lambda *_: base}


# ─── EligibilityRule → RuleSpec conversion ───────────────────────────────────

def _income_leaf(rule: Any, household_size: int | None) -> RuleLeaf:
    limit = rule.income_limit or {}

    def _get(k: str, default: Any = None) -> Any:
        if isinstance(limit, dict):
            return limit.get(k, default)
        return getattr(limit, k, default)

    unit = _get("unit") or rule.threshold_unit or "usd"
    value = float(_get("value") or rule.threshold_value or 0.0)
    gross_or_net = (_get("gross_or_net") or "gross").lower()

    if unit == "pct_fpl":
        threshold = fpl_annual(household_size) * (value / 100.0)
        if gross_or_net == "net":
            # compare gross income against a net test by undoing the deduction
            threshold = threshold / _NET_DEDUCTION_FACTOR
        unit_label = "usd/year"
    elif unit in ("usd_month", "usd/month"):
        threshold = value * 12.0
        unit_label = "usd/year"
    else:  # absolute annual dollars
        threshold = value
        unit_label = "usd/year"

    return RuleLeaf(
        field="annual_income",
        operator=Operator.LTE,
        value=round(threshold, 2),
        description=rule.description,
        citation=rule.regulatory_citation,
        unit=unit_label,
        is_hard_requirement=rule.is_hard_requirement,
        weight=rule.weight,
    )


def _age_node(rule: Any) -> RuleLeaf | RuleGroup:
    req = rule.age_requirement or {}
    lo = req.get("min") if isinstance(req, dict) else getattr(req, "min", None)
    hi = req.get("max") if isinstance(req, dict) else getattr(req, "max", None)
    or_disability = (
        req.get("or_disability") if isinstance(req, dict) else getattr(req, "or_disability", False)
    )

    if lo is not None and hi is not None:
        age_leaf: RuleLeaf | RuleGroup = RuleLeaf(
            field="age", operator=Operator.RANGE, value=[lo, hi],
            description=rule.description, citation=rule.regulatory_citation,
        )
    elif lo is not None:
        age_leaf = RuleLeaf(
            field="age", operator=Operator.GTE, value=lo,
            description=rule.description, citation=rule.regulatory_citation,
        )
    elif hi is not None:
        age_leaf = RuleLeaf(
            field="age", operator=Operator.LTE, value=hi,
            description=rule.description, citation=rule.regulatory_citation,
        )
    else:
        age_leaf = RuleLeaf(
            field="age", operator=Operator.EXISTS,
            description=rule.description, citation=rule.regulatory_citation,
        )

    if or_disability:
        return RuleGroup(
            op=LogicalOp.OR,
            children=[
                age_leaf,
                RuleLeaf(field="is_disabled", operator=Operator.BOOLEAN, value=True,
                         description="Qualifying disability", citation=rule.regulatory_citation),
            ],
            description=rule.description,
        )
    return age_leaf


def _citizenship_leaf(rule: Any) -> RuleLeaf:
    allowed = rule.citizenship_requirement or [
        "us_citizen", "permanent_resident", "refugee", "asylee",
    ]
    return RuleLeaf(
        field="citizenship_status", operator=Operator.IN, value=list(allowed),
        description=rule.description, citation=rule.regulatory_citation,
        is_hard_requirement=rule.is_hard_requirement, weight=rule.weight,
    )


def _asset_leaf(rule: Any) -> RuleLeaf:
    return RuleLeaf(
        field="asset_value", operator=Operator.LTE,
        value=float(rule.threshold_value or 0.0),
        description=rule.description, citation=rule.regulatory_citation,
        unit="usd", is_hard_requirement=rule.is_hard_requirement, weight=rule.weight,
    )


def _boolean_leaf(rule: Any, field: str) -> RuleLeaf:
    return RuleLeaf(
        field=field, operator=Operator.BOOLEAN, value=True,
        description=rule.description, citation=rule.regulatory_citation,
        is_hard_requirement=rule.is_hard_requirement, weight=rule.weight,
    )


def _exists_leaf(rule: Any, field: str) -> RuleLeaf:
    return RuleLeaf(
        field=field, operator=Operator.EXISTS,
        description=rule.description, citation=rule.regulatory_citation,
        is_hard_requirement=rule.is_hard_requirement, weight=rule.weight,
    )


def eligibility_rule_to_spec(rule: Any, household_size: int | None = None) -> RuleSpec:
    """Convert one seed `EligibilityRule` into an engine `RuleSpec`."""
    rule_type = str(getattr(rule.rule_type, "value", rule.rule_type)).lower()

    if rule_type == "income":
        expr: Any = _income_leaf(rule, household_size)
    elif rule_type == "age":
        expr = _age_node(rule)
    elif rule_type == "categorical":
        # categorical rules in the seed are age-or-disability style
        expr = _age_node(rule)
    elif rule_type == "citizenship":
        expr = _citizenship_leaf(rule)
    elif rule_type == "asset":
        expr = _asset_leaf(rule)
    elif rule_type == "veteran":
        expr = _boolean_leaf(rule, "is_veteran")
    elif rule_type == "student":
        expr = _boolean_leaf(rule, "is_student")
    elif rule_type == "residency":
        expr = _exists_leaf(rule, "state_of_residence")
    elif rule_type == "employment":
        # soft requirement (e.g. ABAWD work rules) — best-effort presence check
        expr = _exists_leaf(rule, "employment_status")
    elif rule_type == "disability":
        expr = _boolean_leaf(rule, "is_disabled")
    elif rule_type == "household":
        expr = _exists_leaf(rule, "household_size")
    else:
        expr = _exists_leaf(rule, "state_of_residence")

    return RuleSpec(
        rule_code=rule.rule_code,
        rule_type=rule_type,
        description=rule.description,
        citation=rule.regulatory_citation,
        expression=expr,
        is_hard_requirement=rule.is_hard_requirement,
        weight=rule.weight,
        benefit_id=rule.benefit_id,
    )


def specs_for_benefit(
    rules: list[Any], benefit_id: str, household_size: int | None = None
) -> list[RuleSpec]:
    """All RuleSpecs for one benefit, in seed order."""
    return [
        eligibility_rule_to_spec(r, household_size)
        for r in rules
        if r.benefit_id == benefit_id and getattr(r, "is_active", True)
    ]
