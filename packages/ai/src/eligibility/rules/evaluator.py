"""
Rule Evaluator — walks a RuleSpec expression tree against a citizen profile.

Three-valued logic:
    PASS         → all rules satisfied
    FAIL         → at least one hard requirement failed
    INDETERMINATE → some leaf returned None (missing data)

Supports:
- Nested AND / OR / NOT groups
- Dynamic thresholds (e.g. FPL-based income limits depend on household size)
- Short-circuiting for performance
- Records WHICH field was missing or which sub-branch failed
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Callable
from pydantic import BaseModel, Field

from ..schemas.rule import (
    RuleSpec, RuleNode, RuleLeaf, RuleGroup, Operator, LogicalOp,
)
from .expressions import ExpressionEngine
from .field_access import get_field_value, FieldAccessError


class EvalStatus(str, Enum):
    PASS          = "pass"
    FAIL          = "fail"
    INDETERMINATE = "indeterminate"


class EvaluationContext(BaseModel):
    """
    Context passed to rule evaluation — beyond just the profile.

    Carries dynamic threshold functions, state-specific overrides, and other
    inputs that rules might need at evaluation time.
    """
    model_config = {"arbitrary_types_allowed": True}

    citizen_profile: Any
    state_overrides: dict[str, Any] = Field(default_factory=dict)
    dynamic_thresholds: dict[str, Callable[..., float]] = Field(default_factory=dict)
    knowledge_graph_facts: dict[str, Any] = Field(default_factory=dict)
    evaluation_date: str | None = None


class RuleEvaluation(BaseModel):
    """Result of evaluating one RuleSpec."""
    rule_code: str
    description: str
    citation: str | None = None
    status: EvalStatus
    passed: bool = Field(..., description="True only when status == PASS")
    is_hard_requirement: bool = True
    weight: float = 1.0

    # Operand values at the time of evaluation
    actual_value: Any = None
    expected: Any = None
    operator_label: str | None = None

    # Provenance
    fields_used: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    used_dynamic_threshold: bool = False
    branch_trace: list[str] = Field(default_factory=list, description="Path through the expression tree")
    reasoning: str | None = None


# ─── The Evaluator ───────────────────────────────────────────────────────────

class RuleEvaluator:
    """
    Evaluates a RuleSpec against an EvaluationContext.

    Stateless beyond the context — safe for concurrent use across rules.
    """

    def __init__(self, expr_engine: ExpressionEngine | None = None):
        self.expr = expr_engine or ExpressionEngine()

    def evaluate(self, rule: RuleSpec, ctx: EvaluationContext) -> RuleEvaluation:
        """Evaluate a single rule and return a structured result."""
        fields_used: set[str] = set()
        missing_fields: set[str] = set()
        branch_trace: list[str] = []

        status, dominant_field, actual_summary, expected_summary, op_label = self._eval_node(
            rule.expression, ctx, fields_used, missing_fields, branch_trace,
        )

        passed = status == EvalStatus.PASS
        return RuleEvaluation(
            rule_code=rule.rule_code,
            description=rule.description,
            citation=rule.citation,
            status=status,
            passed=passed,
            is_hard_requirement=rule.is_hard_requirement,
            weight=rule.weight,
            actual_value=actual_summary,
            expected=expected_summary,
            operator_label=op_label,
            fields_used=sorted(fields_used),
            missing_fields=sorted(missing_fields),
            branch_trace=branch_trace,
            reasoning=self._build_reasoning(rule, status, actual_summary, expected_summary, op_label),
        )

    def evaluate_batch(
        self,
        rules: list[RuleSpec],
        ctx: EvaluationContext,
    ) -> list[RuleEvaluation]:
        return [self.evaluate(r, ctx) for r in rules]

    # ─── Internal: recursive node evaluation ─────────────────────────────────

    def _eval_node(
        self,
        node: RuleNode,
        ctx: EvaluationContext,
        fields_used: set[str],
        missing_fields: set[str],
        branch_trace: list[str],
    ) -> tuple[EvalStatus, str | None, Any, Any, str | None]:
        """
        Returns (status, dominant_field, actual_value, expected, operator_label).

        dominant_field/actual/expected/operator are used for the top-level summary
        and may be None for nested groups.
        """
        if isinstance(node, RuleLeaf):
            return self._eval_leaf(node, ctx, fields_used, missing_fields, branch_trace)
        if isinstance(node, RuleGroup):
            return self._eval_group(node, ctx, fields_used, missing_fields, branch_trace)
        raise ValueError(f"Unknown node type: {type(node).__name__}")

    def _eval_leaf(
        self,
        leaf: RuleLeaf,
        ctx: EvaluationContext,
        fields_used: set[str],
        missing_fields: set[str],
        branch_trace: list[str],
    ) -> tuple[EvalStatus, str, Any, Any, str]:
        fields_used.add(leaf.field)

        try:
            actual = get_field_value(ctx.citizen_profile, leaf.field)
        except FieldAccessError:
            actual = None

        expected = leaf.value
        used_dynamic = False
        if leaf.dynamic_threshold:
            fn = ctx.dynamic_thresholds.get(leaf.dynamic_threshold)
            if fn is not None:
                try:
                    expected = fn(ctx)
                    used_dynamic = True
                except Exception:
                    expected = leaf.value

        result = self.expr.evaluate(leaf.operator, actual, expected)

        if result is None:
            missing_fields.add(leaf.field)
            status = EvalStatus.INDETERMINATE
        elif result is True:
            status = EvalStatus.PASS
        else:
            status = EvalStatus.FAIL

        branch_trace.append(
            f"leaf:{leaf.field} {leaf.operator.value} "
            f"{_short(expected)} (actual={_short(actual)}) → {status.value}"
        )
        return status, leaf.field, actual, expected, leaf.operator.value

    def _eval_group(
        self,
        group: RuleGroup,
        ctx: EvaluationContext,
        fields_used: set[str],
        missing_fields: set[str],
        branch_trace: list[str],
    ) -> tuple[EvalStatus, str | None, Any, Any, str]:
        branch_trace.append(f"group:{group.op.value}<{len(group.children)}>")

        if group.op == LogicalOp.NOT:
            child_status, df, av, ev, ol = self._eval_node(
                group.children[0], ctx, fields_used, missing_fields, branch_trace,
            )
            if child_status == EvalStatus.PASS:
                return EvalStatus.FAIL, df, av, ev, f"NOT {ol or 'expr'}"
            if child_status == EvalStatus.FAIL:
                return EvalStatus.PASS, df, av, ev, f"NOT {ol or 'expr'}"
            return EvalStatus.INDETERMINATE, df, av, ev, f"NOT {ol or 'expr'}"

        child_results: list[tuple[EvalStatus, str | None, Any, Any, str | None]] = []
        for child in group.children:
            child_results.append(
                self._eval_node(child, ctx, fields_used, missing_fields, branch_trace)
            )

        statuses = [c[0] for c in child_results]

        if group.op == LogicalOp.AND:
            if any(s == EvalStatus.FAIL for s in statuses):
                first_fail = next(c for c in child_results if c[0] == EvalStatus.FAIL)
                return EvalStatus.FAIL, *first_fail[1:]
            if any(s == EvalStatus.INDETERMINATE for s in statuses):
                first_indet = next(c for c in child_results if c[0] == EvalStatus.INDETERMINATE)
                return EvalStatus.INDETERMINATE, *first_indet[1:]
            first_pass = next(c for c in child_results if c[0] == EvalStatus.PASS)
            return EvalStatus.PASS, *first_pass[1:]

        if group.op == LogicalOp.OR:
            if any(s == EvalStatus.PASS for s in statuses):
                first_pass = next(c for c in child_results if c[0] == EvalStatus.PASS)
                return EvalStatus.PASS, *first_pass[1:]
            if all(s == EvalStatus.FAIL for s in statuses):
                first_fail = child_results[0]
                return EvalStatus.FAIL, *first_fail[1:]
            indet = next(c for c in child_results if c[0] == EvalStatus.INDETERMINATE)
            return EvalStatus.INDETERMINATE, *indet[1:]

        raise ValueError(f"Unknown logical operator: {group.op}")

    # ─── Reasoning ───────────────────────────────────────────────────────────

    @staticmethod
    def _build_reasoning(
        rule: RuleSpec, status: EvalStatus, actual: Any, expected: Any, op_label: str | None,
    ) -> str:
        if status == EvalStatus.PASS:
            return f"PASS: {rule.description} ({_short(actual)} {op_label or '?'} {_short(expected)})."
        if status == EvalStatus.FAIL:
            return f"FAIL: {rule.description} ({_short(actual)} not {op_label or '?'} {_short(expected)})."
        return f"INDETERMINATE: cannot evaluate '{rule.description}' — missing required information."


def _short(v: Any, max_len: int = 40) -> str:
    s = str(v)
    return s if len(s) <= max_len else s[:max_len - 1] + "…"
