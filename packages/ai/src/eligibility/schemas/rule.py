"""Rule schemas — the typed expression tree."""
from __future__ import annotations

from enum import Enum
from typing import Any, Literal, Union
from pydantic import BaseModel, Field, field_validator


class Operator(str, Enum):
    """Comparison operators supported by the rule engine."""
    EQ      = "=="
    NE      = "!="
    GT      = ">"
    LT      = "<"
    GTE     = ">="
    LTE     = "<="
    IN      = "in"
    NOT_IN  = "not_in"
    EXISTS  = "exists"          # field is not None
    NOT_EXISTS = "not_exists"
    RANGE   = "range"           # value within [min, max] inclusive
    BOOLEAN = "boolean"         # field truthy
    CONTAINS = "contains"       # for lists/strings
    REGEX   = "regex"


class LogicalOp(str, Enum):
    """Logical combinators for nested expressions."""
    AND  = "AND"
    OR   = "OR"
    NOT  = "NOT"


# ─── Leaf node: a single field comparison ────────────────────────────────────

class RuleLeaf(BaseModel):
    """
    A single atomic comparison on one profile field.

    Examples:
        RuleLeaf(field="annual_income", operator=Operator.LTE, value=33500)
        RuleLeaf(field="citizenship_status", operator=Operator.IN,
                 value=["us_citizen", "permanent_resident"])
        RuleLeaf(field="age", operator=Operator.RANGE, value=[18, 64])
        RuleLeaf(field="is_veteran", operator=Operator.BOOLEAN, value=True)
    """
    type: Literal["leaf"] = "leaf"
    field: str = Field(..., description="Profile field path, e.g. 'annual_income' or 'household.size'")
    operator: Operator
    value: Any = None

    # Optional: dynamic threshold computed from context (e.g. FPL × household_size)
    dynamic_threshold: str | None = Field(
        None,
        description="Name of a contextual function to compute threshold at eval time, "
                    "e.g. 'fpl_threshold_130_pct'"
    )

    # Meta for human display
    description: str | None = None
    citation: str | None = None
    unit: str | None = None
    is_hard_requirement: bool = True
    weight: float = Field(1.0, ge=0.0)

    @field_validator("value")
    @classmethod
    def coerce_range(cls, v: Any, info: Any) -> Any:
        operator = info.data.get("operator") if info.data else None
        if operator == Operator.RANGE and v is not None:
            if not (isinstance(v, (list, tuple)) and len(v) == 2):
                raise ValueError("RANGE operator requires value = [min, max]")
        return v


# ─── Group node: combined leaves/groups ──────────────────────────────────────

class RuleGroup(BaseModel):
    """
    A logical combination of child nodes (leaves or sub-groups).

    Examples:
        AND of two leaves:    Group(op=AND, children=[leaf1, leaf2])
        Nested OR:            Group(op=AND, children=[leaf1, Group(op=OR, children=[l2, l3])])
        Negation:             Group(op=NOT, children=[leaf1])  (only one child allowed)
    """
    type: Literal["group"] = "group"
    op: LogicalOp
    children: list["RuleNode"] = Field(..., min_length=1)
    description: str | None = None

    @field_validator("children")
    @classmethod
    def validate_not_arity(cls, v: list, info: Any) -> list:
        op = info.data.get("op") if info.data else None
        if op == LogicalOp.NOT and len(v) != 1:
            raise ValueError("NOT operator requires exactly one child")
        return v


RuleNode = Union[RuleLeaf, RuleGroup]
RuleGroup.model_rebuild()


# ─── Top-level rule specification ────────────────────────────────────────────

class RuleSpec(BaseModel):
    """
    A complete rule for one benefit program.

    A RuleSpec is the typed tree root that gets evaluated against a citizen profile.
    Programs typically have multiple RuleSpecs (one per logical eligibility criterion).
    """
    rule_code: str = Field(..., description="Unique rule code, e.g. 'SNAP_GROSS_INCOME'")
    rule_type: str = Field(..., description="income|age|citizenship|residency|household|...")
    description: str = Field(..., description="Human-readable rule statement")
    citation: str | None = Field(None, description="Regulatory citation")

    # The actual expression tree
    expression: RuleNode

    # Meta
    is_hard_requirement: bool = True
    weight: float = Field(1.0, ge=0.0)
    benefit_id: str | None = None
    program_code: str | None = None

    # For audit
    rule_version: str = "1.0"
    effective_date: str | None = None
