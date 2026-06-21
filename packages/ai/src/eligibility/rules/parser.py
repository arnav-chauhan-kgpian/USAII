"""
Rule Parser — converts multiple input formats into a typed RuleSpec.

Supported input formats:
1. **Native dict** — JSON shape matching RuleSpec.
2. **DSL string** — compact text form like:
       income.annual <= 33500 AND citizenship_status IN ['us_citizen', 'permanent_resident']
3. **Knowledge graph EligibilityRule** — converts the knowledge-layer rule
   (with typed fields like income_limit, age_requirement) into a RuleSpec tree.

The DSL parser is a small recursive-descent parser — production-safe (no eval).
"""
from __future__ import annotations

import re
from typing import Any
from pydantic import ValidationError

from ..schemas.rule import (
    RuleSpec, RuleNode, RuleLeaf, RuleGroup, Operator, LogicalOp,
)


class RuleParseError(Exception):
    """Raised when a rule definition cannot be parsed."""


class RuleParser:
    """
    Parses rule definitions into RuleSpec.

    Multi-format: dict (native), DSL string, or knowledge-graph EligibilityRule.
    """

    # ─── Native dict parsing ─────────────────────────────────────────────────

    def from_dict(self, data: dict[str, Any]) -> RuleSpec:
        try:
            return RuleSpec.model_validate(data)
        except ValidationError as e:
            raise RuleParseError(f"Invalid rule spec: {e}") from e

    # ─── DSL string parsing ──────────────────────────────────────────────────

    def from_dsl(
        self,
        dsl: str,
        *,
        rule_code: str,
        rule_type: str,
        description: str,
        citation: str | None = None,
        is_hard_requirement: bool = True,
    ) -> RuleSpec:
        """
        Parse a DSL string into a RuleSpec.

        Supported syntax:
            field <op> value
            field IN ['a', 'b', 'c']
            field RANGE [min, max]
            field EXISTS
            expression AND expression
            expression OR expression
            NOT expression
            (expression)
        """
        tokens = _tokenize(dsl)
        parser = _DSLParser(tokens)
        expression = parser.parse_expression()
        if parser.position < len(tokens):
            raise RuleParseError(f"Unexpected trailing tokens: {tokens[parser.position:]}")

        return RuleSpec(
            rule_code=rule_code,
            rule_type=rule_type,
            description=description,
            citation=citation,
            expression=expression,
            is_hard_requirement=is_hard_requirement,
        )

    # ─── Knowledge-graph EligibilityRule converter ───────────────────────────

    def from_knowledge_rule(self, kg_rule: Any) -> RuleSpec:
        """
        Convert a knowledge-layer EligibilityRule (with typed fields like
        income_limit, age_requirement, citizenship_requirement) into a RuleSpec.

        This is how the knowledge graph plugs into the engine.
        """
        leaves: list[RuleNode] = []

        if kg_rule.income_limit is not None:
            il = kg_rule.income_limit
            dynamic = None
            value: Any = il.value
            if il.unit == "pct_fpl":
                dynamic = "fpl_threshold"
                value = il.value
            elif il.unit == "pct_ami":
                dynamic = "ami_threshold"
            elif il.unit == "pct_smi":
                dynamic = "smi_threshold"
            field_name = "annual_income" if il.gross_or_net == "gross" else "net_annual_income"
            leaves.append(RuleLeaf(
                field=field_name, operator=Operator.LTE, value=value,
                dynamic_threshold=dynamic, unit=il.unit,
                description=kg_rule.description, citation=kg_rule.regulatory_citation,
                is_hard_requirement=kg_rule.is_hard_requirement, weight=kg_rule.weight,
            ))

        if kg_rule.age_requirement is not None:
            ar = kg_rule.age_requirement
            if "min" in ar and "max" in ar:
                leaves.append(RuleLeaf(
                    field="age", operator=Operator.RANGE, value=[ar["min"], ar["max"]],
                    description=kg_rule.description, citation=kg_rule.regulatory_citation,
                ))
            elif "min" in ar:
                leaves.append(RuleLeaf(
                    field="age", operator=Operator.GTE, value=ar["min"],
                    description=kg_rule.description, citation=kg_rule.regulatory_citation,
                ))
            elif "max" in ar:
                leaves.append(RuleLeaf(
                    field="age", operator=Operator.LTE, value=ar["max"],
                    description=kg_rule.description, citation=kg_rule.regulatory_citation,
                ))

        if kg_rule.citizenship_requirement:
            leaves.append(RuleLeaf(
                field="citizenship_status", operator=Operator.IN,
                value=kg_rule.citizenship_requirement,
                description=kg_rule.description, citation=kg_rule.regulatory_citation,
            ))

        if kg_rule.household_size:
            hs = kg_rule.household_size
            if "min" in hs and "max" in hs:
                leaves.append(RuleLeaf(
                    field="household_size", operator=Operator.RANGE, value=[hs["min"], hs["max"]],
                ))

        if kg_rule.disability_requirement is True:
            leaves.append(RuleLeaf(field="is_disabled", operator=Operator.BOOLEAN, value=True))
        if kg_rule.veteran_requirement is True:
            leaves.append(RuleLeaf(field="is_veteran", operator=Operator.BOOLEAN, value=True))

        if (
            kg_rule.operator and kg_rule.threshold_value is not None
            and not leaves  # only use generic if nothing else matched
        ):
            op_map = {
                "lte": Operator.LTE, "gte": Operator.GTE, "lt": Operator.LT,
                "gt": Operator.GT, "eq": Operator.EQ, "in": Operator.IN,
            }
            op = op_map.get(kg_rule.operator)
            if op is not None:
                leaves.append(RuleLeaf(
                    field=kg_rule.rule_logic.get("field", "annual_income"),
                    operator=op, value=kg_rule.threshold_value,
                    unit=kg_rule.threshold_unit,
                ))

        if not leaves:
            raise RuleParseError(
                f"KG rule '{kg_rule.rule_code}' has no convertible conditions"
            )

        expression: RuleNode = (
            leaves[0] if len(leaves) == 1
            else RuleGroup(op=LogicalOp.AND, children=leaves)
        )

        return RuleSpec(
            rule_code=kg_rule.rule_code,
            rule_type=kg_rule.rule_type.value if hasattr(kg_rule.rule_type, "value") else str(kg_rule.rule_type),
            description=kg_rule.description,
            citation=kg_rule.regulatory_citation,
            expression=expression,
            is_hard_requirement=kg_rule.is_hard_requirement,
            weight=kg_rule.weight,
            benefit_id=kg_rule.benefit_id,
        )


# ─── DSL: tokenizer ──────────────────────────────────────────────────────────

_TOKEN_RE = re.compile(r"""
    \s*(?:
        (?P<lparen>\() |
        (?P<rparen>\)) |
        (?P<lbracket>\[) |
        (?P<rbracket>\]) |
        (?P<comma>,) |
        (?P<op>>=|<=|==|!=|>|<|=) |
        (?P<and>\bAND\b) |
        (?P<or>\bOR\b) |
        (?P<not>\bNOT\b) |
        (?P<kw_in>\bIN\b) |
        (?P<kw_not_in>\bNOT_IN\b) |
        (?P<kw_range>\bRANGE\b) |
        (?P<kw_exists>\bEXISTS\b) |
        (?P<kw_not_exists>\bNOT_EXISTS\b) |
        (?P<kw_contains>\bCONTAINS\b) |
        (?P<kw_true>\bTRUE\b|\btrue\b) |
        (?P<kw_false>\bFALSE\b|\bfalse\b) |
        (?P<kw_null>\bNULL\b|\bnull\b|\bNone\b) |
        (?P<number>-?\d+(?:\.\d+)?) |
        (?P<string>'[^']*'|"[^"]*") |
        (?P<identifier>[a-zA-Z_][a-zA-Z_0-9.]*)
    )
""", re.VERBOSE)


def _tokenize(text: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        match = _TOKEN_RE.match(text, pos)
        if not match:
            raise RuleParseError(f"Unexpected character at position {pos}: {text[pos:pos+20]!r}")
        for kind, value in match.groupdict().items():
            if value is not None:
                tokens.append((kind, value))
                break
        pos = match.end()
    return tokens


# ─── DSL: recursive descent parser ───────────────────────────────────────────

_OP_MAP = {">=": Operator.GTE, "<=": Operator.LTE, "==": Operator.EQ, "=": Operator.EQ,
           "!=": Operator.NE, ">": Operator.GT, "<": Operator.LT}


class _DSLParser:
    """
    Grammar:
        expression  := or_expr
        or_expr     := and_expr ( OR and_expr )*
        and_expr    := not_expr ( AND not_expr )*
        not_expr    := NOT not_expr | atom
        atom        := '(' expression ')' | leaf
        leaf        := identifier (binary_op value | IN list | NOT_IN list | RANGE list
                                  | EXISTS | NOT_EXISTS | CONTAINS value)
        value       := number | string | TRUE | FALSE | NULL
        list        := '[' value (',' value)* ']'
    """

    def __init__(self, tokens: list[tuple[str, str]]):
        self.tokens = tokens
        self.position = 0

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def consume(self) -> tuple[str, str]:
        t = self.tokens[self.position]
        self.position += 1
        return t

    def expect(self, kind: str) -> tuple[str, str]:
        if self.peek() is None or self.peek()[0] != kind:
            raise RuleParseError(f"Expected {kind}, got {self.peek()}")
        return self.consume()

    def parse_expression(self) -> RuleNode:
        return self.parse_or()

    def parse_or(self) -> RuleNode:
        left = self.parse_and()
        children = [left]
        while self.peek() and self.peek()[0] == "or":
            self.consume()
            children.append(self.parse_and())
        if len(children) == 1:
            return children[0]
        return RuleGroup(op=LogicalOp.OR, children=children)

    def parse_and(self) -> RuleNode:
        left = self.parse_not()
        children = [left]
        while self.peek() and self.peek()[0] == "and":
            self.consume()
            children.append(self.parse_not())
        if len(children) == 1:
            return children[0]
        return RuleGroup(op=LogicalOp.AND, children=children)

    def parse_not(self) -> RuleNode:
        if self.peek() and self.peek()[0] == "not":
            self.consume()
            return RuleGroup(op=LogicalOp.NOT, children=[self.parse_not()])
        return self.parse_atom()

    def parse_atom(self) -> RuleNode:
        if self.peek() and self.peek()[0] == "lparen":
            self.consume()
            expr = self.parse_expression()
            self.expect("rparen")
            return expr
        return self.parse_leaf()

    def parse_leaf(self) -> RuleLeaf:
        identifier = self.expect("identifier")[1]
        if self.peek() is None:
            raise RuleParseError(f"Expected operator after '{identifier}'")

        kind, value = self.peek()
        if kind == "op":
            self.consume()
            operand = self.parse_value()
            return RuleLeaf(field=identifier, operator=_OP_MAP[value], value=operand)
        if kind == "kw_in":
            self.consume()
            return RuleLeaf(field=identifier, operator=Operator.IN, value=self.parse_list())
        if kind == "kw_not_in":
            self.consume()
            return RuleLeaf(field=identifier, operator=Operator.NOT_IN, value=self.parse_list())
        if kind == "kw_range":
            self.consume()
            return RuleLeaf(field=identifier, operator=Operator.RANGE, value=self.parse_list())
        if kind == "kw_exists":
            self.consume()
            return RuleLeaf(field=identifier, operator=Operator.EXISTS, value=True)
        if kind == "kw_not_exists":
            self.consume()
            return RuleLeaf(field=identifier, operator=Operator.NOT_EXISTS, value=True)
        if kind == "kw_contains":
            self.consume()
            return RuleLeaf(field=identifier, operator=Operator.CONTAINS, value=self.parse_value())

        raise RuleParseError(f"Unexpected operator after '{identifier}': {(kind, value)}")

    def parse_value(self) -> Any:
        t = self.peek()
        if t is None:
            raise RuleParseError("Expected value")
        kind, value = self.consume()
        if kind == "number":
            return float(value) if "." in value else int(value)
        if kind == "string":
            return value[1:-1]
        if kind == "kw_true":
            return True
        if kind == "kw_false":
            return False
        if kind == "kw_null":
            return None
        if kind == "identifier":
            return value
        raise RuleParseError(f"Expected value, got {(kind, value)}")

    def parse_list(self) -> list[Any]:
        self.expect("lbracket")
        items: list[Any] = []
        if self.peek() and self.peek()[0] != "rbracket":
            items.append(self.parse_value())
            while self.peek() and self.peek()[0] == "comma":
                self.consume()
                items.append(self.parse_value())
        self.expect("rbracket")
        return items
