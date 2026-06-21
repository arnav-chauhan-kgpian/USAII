"""
Expression Engine — evaluates a single Operator against (actual, expected) values.

Pure, deterministic, no side effects. Returns a tri-valued result:
    True   → comparison holds
    False  → comparison does not hold
    None   → comparison cannot be evaluated (actual is None / unknown)

The tri-valued logic is critical: missing data must NOT silently fail rules.
"""
from __future__ import annotations

import re
from typing import Any
from ..schemas.rule import Operator


class ExpressionEngine:
    """Evaluates atomic operators. Stateless."""

    @staticmethod
    def evaluate(operator: Operator, actual: Any, expected: Any) -> bool | None:
        """
        Evaluate one comparison.

        Returns:
            True / False / None (cannot determine — actual is unknown)
        """
        # EXISTS-family checks are special — they don't care if actual is None
        if operator == Operator.EXISTS:
            return actual is not None
        if operator == Operator.NOT_EXISTS:
            return actual is None

        # BOOLEAN compares truthiness
        if operator == Operator.BOOLEAN:
            if actual is None:
                return None
            return bool(actual) == bool(expected)

        # For all other operators, missing actual → indeterminate
        if actual is None:
            return None

        try:
            return _DISPATCH[operator](actual, expected)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def supports(operator: Operator) -> bool:
        return operator in _DISPATCH or operator in (Operator.EXISTS, Operator.NOT_EXISTS, Operator.BOOLEAN)


# ─── Operator implementations ───────────────────────────────────────────────

def _op_eq(a: Any, b: Any) -> bool:
    # Normalize for comparison
    if isinstance(a, str) and isinstance(b, str):
        return a.lower() == b.lower()
    return a == b


def _op_ne(a: Any, b: Any) -> bool:
    return not _op_eq(a, b)


def _op_gt(a: Any, b: Any) -> bool:
    return float(a) > float(b)


def _op_lt(a: Any, b: Any) -> bool:
    return float(a) < float(b)


def _op_gte(a: Any, b: Any) -> bool:
    return float(a) >= float(b)


def _op_lte(a: Any, b: Any) -> bool:
    return float(a) <= float(b)


def _op_in(a: Any, b: Any) -> bool:
    if not isinstance(b, (list, tuple, set)):
        raise TypeError(f"IN requires list/tuple/set, got {type(b).__name__}")
    if isinstance(a, str):
        return a.lower() in [x.lower() if isinstance(x, str) else x for x in b]
    return a in b


def _op_not_in(a: Any, b: Any) -> bool:
    return not _op_in(a, b)


def _op_range(a: Any, b: Any) -> bool:
    """b must be [min, max] inclusive."""
    if not (isinstance(b, (list, tuple)) and len(b) == 2):
        raise TypeError("RANGE expected = [min, max]")
    lo, hi = float(b[0]), float(b[1])
    val = float(a)
    return lo <= val <= hi


def _op_contains(a: Any, b: Any) -> bool:
    if isinstance(a, str):
        return str(b).lower() in a.lower()
    if isinstance(a, (list, tuple, set)):
        return b in a
    raise TypeError(f"CONTAINS requires str/list/set, got {type(a).__name__}")


def _op_regex(a: Any, b: Any) -> bool:
    if not isinstance(a, str) or not isinstance(b, str):
        raise TypeError("REGEX requires both actual and expected to be strings")
    return re.search(b, a) is not None


_DISPATCH: dict[Operator, Any] = {
    Operator.EQ:       _op_eq,
    Operator.NE:       _op_ne,
    Operator.GT:       _op_gt,
    Operator.LT:       _op_lt,
    Operator.GTE:      _op_gte,
    Operator.LTE:      _op_lte,
    Operator.IN:       _op_in,
    Operator.NOT_IN:   _op_not_in,
    Operator.RANGE:    _op_range,
    Operator.CONTAINS: _op_contains,
    Operator.REGEX:    _op_regex,
}
