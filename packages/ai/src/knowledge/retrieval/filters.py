"""Metadata filter builders for retrieval pre-filtering."""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field

from ..entities import BenefitType


class MetadataFilter(BaseModel):
    """
    Structured filter applied BEFORE vector/BM25 search.

    Translates to:
    - WHERE clauses in PostgreSQL pre-filter
    - Pre-mask on the in-memory graph index
    """
    state: str | None = Field(None, description="ISO state code")
    program_types: list[BenefitType] | None = None
    levels: list[str] | None = Field(None, description="federal | state | local")
    tags_any: list[str] | None = None
    tags_all: list[str] | None = None

    # Income bracket filter — used to narrow to programs with relevant thresholds
    income_range_min_usd: float | None = None
    income_range_max_usd: float | None = None

    # Household
    household_size: int | None = None

    # Citizenship — programs that allow this status
    citizenship_status: str | None = None

    # Active status
    active_only: bool = True

    def to_sql_where(self) -> tuple[str, list[Any]]:
        """
        Render as a SQL WHERE clause + parameter list.

        Returns ("AND e.state = $1 AND ...", [val1, val2, ...]).
        """
        clauses: list[str] = []
        params: list[Any] = []
        idx = 1

        if self.state:
            clauses.append(f"(e.state IS NULL OR e.state = ${idx} OR e.federal_or_state = 'federal')")
            params.append(self.state)
            idx += 1

        if self.program_types:
            placeholders = ",".join(f"${idx + i}" for i in range(len(self.program_types)))
            clauses.append(f"e.program_type::text IN ({placeholders})")
            params.extend([pt.value for pt in self.program_types])
            idx += len(self.program_types)

        if self.levels:
            placeholders = ",".join(f"${idx + i}" for i in range(len(self.levels)))
            clauses.append(f"e.federal_or_state IN ({placeholders})")
            params.extend(self.levels)
            idx += len(self.levels)

        if self.tags_any:
            clauses.append(f"e.tags && ${idx}")
            params.append(self.tags_any)
            idx += 1

        if self.tags_all:
            clauses.append(f"e.tags @> ${idx}")
            params.append(self.tags_all)
            idx += 1

        if self.active_only:
            clauses.append(
                "EXISTS (SELECT 1 FROM kg_benefits b WHERE b.id = e.benefit_id AND b.is_active = TRUE)"
            )

        where = " AND ".join(clauses) if clauses else "TRUE"
        return where, params


def build_metadata_filter(
    *,
    state: str | None = None,
    program_types: list[BenefitType] | None = None,
    levels: list[str] | None = None,
    tags: list[str] | None = None,
    income: float | None = None,
    household_size: int | None = None,
    citizenship_status: str | None = None,
) -> MetadataFilter:
    """Convenience builder."""
    return MetadataFilter(
        state=state.upper() if state else None,
        program_types=program_types,
        levels=levels,
        tags_any=tags,
        income_range_max_usd=income,
        household_size=household_size,
        citizenship_status=citizenship_status,
    )
