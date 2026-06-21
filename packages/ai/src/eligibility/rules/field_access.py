"""Safe dotted-path field access on Pydantic models / dicts."""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel


class FieldAccessError(Exception):
    """Raised when a field path cannot be resolved AT ALL (vs. being None)."""


_MISSING = object()


def get_field_value(obj: Any, path: str) -> Any:
    """
    Resolve a dotted field path against a Pydantic model or dict.

    Returns the value at the path, or None if any intermediate is None.
    Raises FieldAccessError ONLY if the field name doesn't exist in the schema.

    Examples:
        get_field_value(profile, "annual_income")              → 28000
        get_field_value(profile, "additional_info.has_assets") → True
        get_field_value(profile, "income_type.value")          → "employed"  (enum .value)
    """
    if obj is None:
        return None

    current: Any = obj
    for part in path.split("."):
        if current is None:
            return None

        if isinstance(current, BaseModel):
            if part not in current.model_fields and not hasattr(current, part):
                raise FieldAccessError(f"Field '{part}' does not exist on {type(current).__name__}")
            current = getattr(current, part, _MISSING)
            if current is _MISSING:
                return None
        elif isinstance(current, dict):
            current = current.get(part, _MISSING)
            if current is _MISSING:
                return None
        elif hasattr(current, part):
            current = getattr(current, part)
        else:
            return None

        # Auto-unwrap enums when accessed as final value
        if hasattr(current, "value") and hasattr(current, "name") and not isinstance(current, (dict, list)):
            # It's an Enum-like
            from enum import Enum
            if isinstance(current, Enum):
                # Don't unwrap mid-path; the next iteration handles `.value` if requested
                pass

    # Unwrap Enum at the very end (so leaves like income_type compare as strings)
    from enum import Enum
    if isinstance(current, Enum):
        current = current.value

    return current
