"""
The Master Orchestrator Graph — coordinates all 6 agents.

Workflow:

    user_message
         ↓
    [router]  ←──────────────┐
         ↓                   │
    [intake_agent] ──────────┤  (loop until profile complete)
         ↓                   │
    [eligibility_agent]      │
         ↓                   │
    [prioritization_agent]   │
         ↓                   │
    [explainability_agent]   │
         ↓                   │
    [application_copilot]    │
         ↓                   │
    [escalation_check] ──┐   │
         ↓               ↓   │
    [final_response] [escalation_agent]
         ↓               ↓
        END             END

All nodes emit audit events. State is checkpointed so the conversation
can be paused, resumed, or replayed.
"""
from __future__ import annotations

import logging
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from ..agents import (
    IntakeAgent,
    EligibilityAgent,
    PrioritizationAgent,
    ExplainabilityAgent,
    ApplicationCopilotAgent,
    EscalationAgent,
)
from ..schemas.citizen import CitizenProfile
from ..schemas.eligibility import EligibilityResult, BenefitProgramRanking
from ..schemas.explainability import Explanation
from ..schemas.application import ApplicationChecklist
from ..schemas.escalation import EscalationPackage
from ..schemas.conversation import AuditEvent, AgentRole
from ..memory import ConversationMemory, get_checkpointer

logger = logging.getLogger(__name__)


# ─── Shared State ────────────────────────────────────────────────────────────

class OrchestratorState(TypedDict, total=False):
    """
    Shared state passed through every node in the graph.

    LangGraph automatically persists this state on every step (with the configured
    checkpointer), so conversations can be paused and resumed.
    """
    # Input
    user_message: str
    conversation_id: str
    citizen_id: str
    user_requested_human: bool

    # Conversation memory
    messages: Annotated[list, add_messages]
    memory: dict[str, Any]                   # serialized ConversationMemory

    # Profile
    citizen_profile: dict[str, Any]          # serialized CitizenProfile
    profile_completeness_pct: float
    intake_complete: bool
    next_question_intent: str | None

    # Eligibility
    candidate_programs: list[dict[str, Any]]
    retrieved_rules:     dict[str, list[dict[str, Any]]]
    eligibility_results: list[dict[str, Any]]  # serialized EligibilityResults
    overall_confidence:  float

    # Prioritization
    ranking: dict[str, Any] | None

    # Explainability
    explanations: list[dict[str, Any]]

    # Application
    application_checklists: list[dict[str, Any]]
    target_benefit_id:       str | None

    # Escalation
    requires_escalation: bool
    escalation_package:  dict[str, Any] | None

    # Output
    final_message: str | None
    audit_events:  list[dict[str, Any]]

    # Error
    error: str | None


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _audit(state: OrchestratorState, event_type: str, actor: AgentRole, payload: dict[str, Any]) -> None:
    """Append an audit event to the state."""
    event = AuditEvent(
        event_type=event_type,
        actor=actor,
        citizen_id=state.get("citizen_id"),
        conversation_id=state.get("conversation_id"),
        resource_type="conversation",
        resource_id=state.get("conversation_id", "unknown"),
        payload=payload,
    ).model_dump(mode="json")
    state.setdefault("audit_events", []).append(event)


def _profile_from_state(state: OrchestratorState) -> CitizenProfile:
    return CitizenProfile(**state.get("citizen_profile", {}))


def _memory_from_state(state: OrchestratorState) -> ConversationMemory:
    raw = state.get("memory") or {}
    return ConversationMemory.deserialize(raw) if raw else ConversationMemory()


# ─── Router Node ─────────────────────────────────────────────────────────────

async def router_node(state: OrchestratorState) -> OrchestratorState:
    """
    Decide which agent path to take based on current state.

    Phase logic:
    - intake_complete=False        → intake_agent
    - intake_complete=True, no results → eligibility_agent
    - results exist, no ranking    → prioritization_agent
    - ranking exists, no explanations → explainability_agent
    - explanations exist, no application → application_copilot
    - default → final_response
    """
    _audit(state, "orchestrator.routing", AgentRole.SYSTEM, {
        "intake_complete": state.get("intake_complete", False),
        "has_eligibility_results": bool(state.get("eligibility_results")),
        "has_ranking": bool(state.get("ranking")),
        "has_explanations": bool(state.get("explanations")),
        "has_application": bool(state.get("application_checklists")),
    })
    return state


def route_after_router(state: OrchestratorState) -> str:
    if not state.get("intake_complete", False):
        return "intake"
    if not state.get("eligibility_results"):
        return "eligibility"
    if not state.get("ranking"):
        return "prioritization"
    if not state.get("explanations"):
        return "explainability"
    if not state.get("application_checklists"):
        return "application"
    return "final"


# ─── Intake Node ─────────────────────────────────────────────────────────────

async def intake_node(state: OrchestratorState) -> OrchestratorState:
    agent = IntakeAgent()
    profile = _profile_from_state(state)
    memory = _memory_from_state(state)

    recent_history = [
        {"role": m["role"] if isinstance(m, dict) else m.role.value,
         "content": m["content"] if isinstance(m, dict) else m.content}
        for m in memory.recent_messages(6)
    ]

    try:
        result = await agent.run(
            user_message=state["user_message"],
            current_profile=profile,
            recent_history=recent_history,
        )
    except Exception as e:
        logger.exception("intake_node.failure")
        state["error"] = f"Intake failed: {e}"
        return state

    new_profile = profile.merge(result.profile_delta)

    state["citizen_profile"] = new_profile.model_dump(mode="json")
    state["profile_completeness_pct"] = new_profile.profile_completeness_pct
    state["intake_complete"] = result.intake_complete
    state["next_question_intent"] = result.next_question_intent
    state["final_message"] = result.message_to_citizen

    _audit(state, "intake_agent.completed", AgentRole.INTAKE, {
        "intake_complete": result.intake_complete,
        "fields_extracted": [k for k, v in result.profile_delta.model_dump(exclude_unset=True).items() if v is not None],
        "contradictions": result.detected_contradictions,
        "latency_ms": agent.last_latency_ms,
        "tokens": agent.last_usage,
    })
    return state


# ─── Eligibility Node ────────────────────────────────────────────────────────

async def eligibility_node(state: OrchestratorState) -> OrchestratorState:
    agent = EligibilityAgent()
    profile = _profile_from_state(state)

    candidate_programs = state.get("candidate_programs") or []
    retrieved_rules    = state.get("retrieved_rules") or {}

    if not candidate_programs:
        # In production, service layer pre-populates these via RAG.
        state["error"] = "No candidate programs in state — RAG pre-fetch required."
        return state

    try:
        result = await agent.run(
            citizen_profile=profile,
            candidate_programs=candidate_programs,
            retrieved_rules=retrieved_rules,
        )
    except Exception as e:
        logger.exception("eligibility_node.failure")
        state["error"] = f"Eligibility check failed: {e}"
        return state

    state["eligibility_results"] = [r.model_dump(mode="json") for r in result.results]
    state["overall_confidence"] = result.overall_confidence
    state["requires_escalation"] = result.requires_human_review

    _audit(state, "eligibility_agent.completed", AgentRole.ELIGIBILITY, {
        "programs_evaluated": len(result.results),
        "eligible_count": result.programs_eligible_count,
        "ineligible_count": result.programs_ineligible_count,
        "overall_confidence": result.overall_confidence,
        "requires_human_review": result.requires_human_review,
        "latency_ms": agent.last_latency_ms,
        "tokens": agent.last_usage,
    })
    return state


# ─── Prioritization Node ─────────────────────────────────────────────────────

async def prioritization_node(state: OrchestratorState) -> OrchestratorState:
    agent = PrioritizationAgent()
    profile = _profile_from_state(state)
    results = [EligibilityResult(**r) for r in state.get("eligibility_results", [])]

    try:
        ranking = await agent.run(
            eligibility_results=results,
            citizen_profile=profile,
            citizen_goals=state.get("messages", []),
        )
    except Exception as e:
        logger.exception("prioritization_node.failure")
        state["error"] = f"Prioritization failed: {e}"
        return state

    state["ranking"] = ranking.model_dump(mode="json")

    _audit(state, "prioritization_agent.completed", AgentRole.PRIORITIZATION, {
        "ranked_count": len(ranking.rankings),
        "top_recommendation": ranking.top_recommendation.program_code if ranking.top_recommendation else None,
        "total_annual_value_usd": ranking.total_estimated_annual_value_usd,
        "latency_ms": agent.last_latency_ms,
    })
    return state


# ─── Explainability Node ─────────────────────────────────────────────────────

async def explainability_node(state: OrchestratorState) -> OrchestratorState:
    agent = ExplainabilityAgent()
    profile = _profile_from_state(state)
    results = [EligibilityResult(**r) for r in state.get("eligibility_results", [])]

    explanations: list[Explanation] = []
    for result in results:
        try:
            explanation = await agent.run(eligibility_result=result, citizen_profile=profile)
            explanations.append(explanation)
        except Exception as e:
            logger.warning(f"explainability_node.skip_{result.program_code}: {e}")

    state["explanations"] = [e.model_dump(mode="json") for e in explanations]

    _audit(state, "explainability_agent.completed", AgentRole.EXPLAINABILITY, {
        "explanations_generated": len(explanations),
    })
    return state


# ─── Application Copilot Node ────────────────────────────────────────────────

async def application_node(state: OrchestratorState) -> OrchestratorState:
    agent = ApplicationCopilotAgent()
    profile = _profile_from_state(state)
    results = [EligibilityResult(**r) for r in state.get("eligibility_results", [])]

    target_id = state.get("target_benefit_id")
    if target_id:
        eligible_targets = [r for r in results if r.benefit_id == target_id and r.eligible]
    else:
        eligible_targets = [r for r in results if r.eligible][:3]

    checklists: list[ApplicationChecklist] = []
    for result in eligible_targets:
        try:
            checklist = await agent.run(
                eligibility_result=result,
                citizen_profile=profile,
                uploaded_documents=[],
            )
            checklists.append(checklist)
        except Exception as e:
            logger.warning(f"application_node.skip_{result.program_code}: {e}")

    state["application_checklists"] = [c.model_dump(mode="json") for c in checklists]

    _audit(state, "application_copilot.completed", AgentRole.APPLICATION, {
        "checklists_generated": len(checklists),
    })
    return state


# ─── Escalation Decision Node ────────────────────────────────────────────────

async def escalation_check_node(state: OrchestratorState) -> OrchestratorState:
    """Deterministic gate — checks if any eligibility result needs escalation."""
    results = [EligibilityResult(**r) for r in state.get("eligibility_results", [])]
    profile = _profile_from_state(state)

    needs_escalation = False
    for result in results:
        should, _ = EscalationAgent.should_escalate(
            result, profile, user_requested=state.get("user_requested_human", False),
        )
        if should:
            needs_escalation = True
            break

    state["requires_escalation"] = needs_escalation
    _audit(state, "escalation_check.completed", AgentRole.SYSTEM, {
        "requires_escalation": needs_escalation,
    })
    return state


def route_after_escalation_check(state: OrchestratorState) -> Literal["escalate", "final"]:
    return "escalate" if state.get("requires_escalation") else "final"


# ─── Escalation Node ─────────────────────────────────────────────────────────

async def escalation_node(state: OrchestratorState) -> OrchestratorState:
    agent = EscalationAgent()
    profile = _profile_from_state(state)
    results = [EligibilityResult(**r) for r in state.get("eligibility_results", [])]

    # Build a package for the lowest-confidence eligible result
    target = min(results, key=lambda r: r.confidence) if results else None
    if target is None:
        return state

    try:
        package = await agent.run(
            eligibility_result=target,
            citizen_profile=profile,
            reasoning_trace=state.get("audit_events", []),
            conversation_id=state.get("conversation_id"),
            user_requested=state.get("user_requested_human", False),
        )
        state["escalation_package"] = package.model_dump(mode="json")
        _audit(state, "escalation_agent.completed", AgentRole.ESCALATION, {
            "priority": package.priority.value,
            "reasons": [r.value for r in package.reasons],
            "sla_hours": package.sla_hours,
            "latency_ms": agent.last_latency_ms,
        })
    except Exception as e:
        logger.exception("escalation_node.failure")
        state["error"] = f"Escalation failed: {e}"

    return state


# ─── Final Response Node ─────────────────────────────────────────────────────

async def final_response_node(state: OrchestratorState) -> OrchestratorState:
    """Compose the final message to the citizen, optionally noting escalation."""
    if state.get("requires_escalation") and state.get("escalation_package"):
        package = state["escalation_package"]
        priority = package.get("priority", "medium")
        sla = package.get("sla_hours", 24)
        message = (
            f"I've found {len(state.get('eligibility_results', []))} programs to look at for you. "
            f"For one of them, I want a human case worker to double-check the details — "
            f"someone will review within {sla} hours. In the meantime, I'll help you move forward "
            f"with the others."
        )
        state["final_message"] = message

    elif not state.get("final_message"):
        ranking = state.get("ranking")
        if ranking and ranking.get("overall_strategy"):
            state["final_message"] = ranking["overall_strategy"]
        else:
            state["final_message"] = "I've finished reviewing your situation. Here's what I found."

    _audit(state, "orchestrator.final_response_composed", AgentRole.SYSTEM, {
        "message_length": len(state.get("final_message", "")),
        "escalation_triggered": state.get("requires_escalation", False),
    })
    return state


# ─── Graph Assembly ──────────────────────────────────────────────────────────

def build_orchestrator_graph() -> StateGraph:
    graph = StateGraph(OrchestratorState)

    graph.add_node("router", router_node)
    graph.add_node("intake", intake_node)
    graph.add_node("eligibility", eligibility_node)
    graph.add_node("prioritization", prioritization_node)
    graph.add_node("explainability", explainability_node)
    graph.add_node("application", application_node)
    graph.add_node("escalation_check", escalation_check_node)
    graph.add_node("escalate", escalation_node)
    graph.add_node("final", final_response_node)

    graph.set_entry_point("router")

    graph.add_conditional_edges(
        "router",
        route_after_router,
        {
            "intake":          "intake",
            "eligibility":     "eligibility",
            "prioritization":  "prioritization",
            "explainability":  "explainability",
            "application":     "application",
            "final":           "final",
        },
    )

    graph.add_edge("intake", "final")
    graph.add_edge("eligibility", "prioritization")
    graph.add_edge("prioritization", "explainability")
    graph.add_edge("explainability", "application")
    graph.add_edge("application", "escalation_check")

    graph.add_conditional_edges(
        "escalation_check",
        route_after_escalation_check,
        {"escalate": "escalate", "final": "final"},
    )

    graph.add_edge("escalate", "final")
    graph.add_edge("final", END)

    return graph


# Compile with checkpointer for persistence
orchestrator_graph = build_orchestrator_graph().compile(checkpointer=get_checkpointer())
