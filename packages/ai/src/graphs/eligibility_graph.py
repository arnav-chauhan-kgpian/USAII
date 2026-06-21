"""
Sentinel — Eligibility LangGraph

Architecture skeleton showing the node/edge structure.
Feature implementation in Phase 2.
"""
from __future__ import annotations

from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages


# ---------------------------------------------------------------------------
# Graph State
# ---------------------------------------------------------------------------

class EligibilityState(TypedDict):
    """State carried through the eligibility determination graph."""
    # Input
    citizen_profile: dict
    benefit_ids: list[str] | None          # None = check all active benefits
    conversation_id: str | None

    # RAG
    query_embedding: list[float] | None
    retrieved_rules: list[dict]             # top-K from pgvector
    reranked_rules: list[dict]              # top-5 after reranking

    # Decisions
    eligibility_results: list[dict]         # one per benefit
    overall_confidence: float

    # Escalation
    requires_human_review: bool
    escalation_reason: str | None
    escalation_priority: str                # low|medium|high|urgent

    # Output
    messages: Annotated[list, add_messages]
    error: str | None


# ---------------------------------------------------------------------------
# Node function stubs (implemented in Phase 2)
# ---------------------------------------------------------------------------

async def embed_citizen_profile(state: EligibilityState) -> EligibilityState:
    """Embed the citizen profile for similarity search against benefit rules."""
    # Implementation: openai.embeddings.create(model=EMBEDDING_MODEL, input=profile_text)
    raise NotImplementedError

async def retrieve_rules(state: EligibilityState) -> EligibilityState:
    """ANN search in pgvector for top-K relevant eligibility rules."""
    # Implementation: SELECT ... ORDER BY embedding <=> $1 LIMIT 20
    raise NotImplementedError

async def rerank_rules(state: EligibilityState) -> EligibilityState:
    """Cross-encoder rerank to top-5 most relevant rules."""
    raise NotImplementedError

async def determine_eligibility(state: EligibilityState) -> EligibilityState:
    """
    GPT-4.1 structured output call.
    Input: citizen profile + reranked rules
    Output: EligibilityDecision (program, eligible, confidence, reasoning, rules_applied)
    """
    raise NotImplementedError

async def generate_explanation(state: EligibilityState) -> EligibilityState:
    """Generate citizen-friendly plain-language explanation of decision."""
    raise NotImplementedError

async def check_confidence_and_route(state: EligibilityState) -> str:
    """
    Routing function: returns edge name based on confidence score.
    ≥0.85 → 'auto_decision'
    0.60–0.85 → 'soft_review'
    <0.60 → 'hard_review'
    """
    confidence = state["overall_confidence"]
    if confidence >= 0.85:
        return "auto_decision"
    elif confidence >= 0.60:
        return "soft_review"
    return "hard_review"

async def auto_decision(state: EligibilityState) -> EligibilityState:
    """Finalize decision without human review."""
    raise NotImplementedError

async def queue_soft_review(state: EligibilityState) -> EligibilityState:
    """Insert into human_reviews with priority=medium, notify case worker."""
    raise NotImplementedError

async def queue_hard_review(state: EligibilityState) -> EligibilityState:
    """Insert into human_reviews with priority=high/urgent, notify supervisor."""
    raise NotImplementedError

async def audit_log(state: EligibilityState) -> EligibilityState:
    """Append immutable audit log entry for this eligibility check."""
    raise NotImplementedError


# ---------------------------------------------------------------------------
# Graph Assembly
# ---------------------------------------------------------------------------

def build_eligibility_graph() -> StateGraph:
    graph = StateGraph(EligibilityState)

    # Add nodes
    graph.add_node("embed_profile", embed_citizen_profile)
    graph.add_node("retrieve_rules", retrieve_rules)
    graph.add_node("rerank_rules", rerank_rules)
    graph.add_node("determine_eligibility", determine_eligibility)
    graph.add_node("generate_explanation", generate_explanation)
    graph.add_node("auto_decision", auto_decision)
    graph.add_node("soft_review", queue_soft_review)
    graph.add_node("hard_review", queue_hard_review)
    graph.add_node("audit_log", audit_log)

    # Sequential edges
    graph.set_entry_point("embed_profile")
    graph.add_edge("embed_profile", "retrieve_rules")
    graph.add_edge("retrieve_rules", "rerank_rules")
    graph.add_edge("rerank_rules", "determine_eligibility")
    graph.add_edge("determine_eligibility", "generate_explanation")

    # Conditional routing based on confidence
    graph.add_conditional_edges(
        "generate_explanation",
        check_confidence_and_route,
        {
            "auto_decision": "auto_decision",
            "soft_review": "soft_review",
            "hard_review": "hard_review",
        },
    )

    # All paths converge to audit log
    graph.add_edge("auto_decision", "audit_log")
    graph.add_edge("soft_review", "audit_log")
    graph.add_edge("hard_review", "audit_log")
    graph.add_edge("audit_log", END)

    return graph


# Compiled graph (import this in services)
eligibility_graph = build_eligibility_graph().compile()
