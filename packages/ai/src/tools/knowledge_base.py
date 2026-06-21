"""Knowledge base & RAG tools — interfaces over pgvector + benefits database."""
from __future__ import annotations

from typing import Any
from langchain_core.tools import tool
from pydantic import BaseModel, Field


class RetrievedRule(BaseModel):
    rule_id: str
    benefit_id: str
    program_code: str
    rule_code: str
    description: str
    citation: str | None = None
    is_hard_requirement: bool = True
    weight: float = 1.0
    rule_logic: dict[str, Any] = Field(default_factory=dict)
    similarity_score: float = Field(0.0, ge=0.0, le=1.0)


class RetrievedBenefit(BaseModel):
    benefit_id: str
    program_code: str
    program_name: str
    agency: str
    level: str
    description: str
    eligibility_summary: str
    required_documents: list[str]


@tool
async def search_benefit_programs(query: str, state_code: str | None = None, top_k: int = 10) -> list[dict]:
    """
    Semantic search across benefit programs using pgvector.

    Use this to find programs that match a citizen's life situation when you don't
    know which programs are relevant. The query should describe the citizen's
    situation in natural language (e.g. "single mother, low income, 2 children").

    Args:
        query: Natural language description of citizen's situation.
        state_code: Optional 2-letter state code to include state-specific programs.
        top_k: How many programs to return.

    Returns:
        List of benefit programs ranked by relevance, each as a dict.
    """
    # Production: embed(query) → pgvector ANN search → JOIN benefits table
    # Returns empty list in skeleton; service layer wires real implementation.
    return []


@tool
async def retrieve_eligibility_rules(
    program_code: str,
    citizen_profile_summary: str,
    top_k: int = 20,
) -> list[dict]:
    """
    Retrieve the most relevant eligibility rules for a given program, given the citizen's situation.

    Uses pgvector ANN search over the benefit_embeddings table, scoped to a specific program.

    Args:
        program_code: e.g. "SNAP", "MEDICAID".
        citizen_profile_summary: Natural-language summary of the citizen for similarity scoring.
        top_k: Number of rules to retrieve before reranking.

    Returns:
        List of RetrievedRule dicts ordered by relevance.
    """
    return []


@tool
async def get_benefit_details(program_code: str) -> dict | None:
    """
    Fetch full benefit program details by program_code.

    Returns program metadata, full eligibility summary, required documents,
    application URL, and parameters needed for benefit-amount estimation.
    """
    return None


@tool
async def get_state_specific_rules(state_code: str, program_code: str) -> list[dict]:
    """
    Get state-specific overrides for a federal program.

    Some federal programs (Medicaid, TANF, LIHEAP) have state-level eligibility
    variations. This tool returns the state-specific overrides if any.

    Args:
        state_code: 2-letter state code.
        program_code: Federal program code.

    Returns:
        List of state-specific rule overrides (may be empty).
    """
    return []
