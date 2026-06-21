"""
Sentinel — Intake LangGraph

Conversational life situation extraction.
Builds a CitizenProfile incrementally across multiple turns.
"""
from __future__ import annotations

from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages


class IntakeState(TypedDict):
    """State for the intake conversation graph."""
    # Conversation context
    messages: Annotated[list, add_messages]
    conversation_id: str
    citizen_id: str

    # Extracted profile delta (what this turn extracted)
    profile_delta: dict

    # Current completeness
    profile_completeness_pct: int
    missing_required_fields: list[str]

    # Flow control
    intake_complete: bool
    next_question_hint: str | None     # what to ask next
    error: str | None


async def classify_and_extract(state: IntakeState) -> IntakeState:
    """
    GPT-4.1 structured extraction.
    Extracts CitizenProfile fields from the latest user message.
    Uses function-calling to output structured CitizenProfileDelta.
    """
    raise NotImplementedError

async def update_profile(state: IntakeState) -> IntakeState:
    """Persist profile_delta to citizen_profiles table."""
    raise NotImplementedError

async def assess_completeness(state: IntakeState) -> IntakeState:
    """
    Calculate profile completeness %.
    Identify remaining missing required fields.
    Determine if intake is complete (≥70% completeness + core fields filled).
    """
    raise NotImplementedError

async def generate_next_question(state: IntakeState) -> IntakeState:
    """
    Generate the next intake question, personalized to what's missing.
    Conversational, empathetic, plain language.
    """
    raise NotImplementedError

async def generate_transition_message(state: IntakeState) -> IntakeState:
    """
    Intake is complete. Generate summary of what was captured
    and transition to eligibility phase.
    """
    raise NotImplementedError

def should_continue_intake(state: IntakeState) -> str:
    if state["intake_complete"]:
        return "transition"
    return "next_question"


def build_intake_graph() -> StateGraph:
    graph = StateGraph(IntakeState)

    graph.add_node("extract", classify_and_extract)
    graph.add_node("update_profile", update_profile)
    graph.add_node("assess_completeness", assess_completeness)
    graph.add_node("next_question", generate_next_question)
    graph.add_node("transition", generate_transition_message)

    graph.set_entry_point("extract")
    graph.add_edge("extract", "update_profile")
    graph.add_edge("update_profile", "assess_completeness")

    graph.add_conditional_edges(
        "assess_completeness",
        should_continue_intake,
        {
            "next_question": "next_question",
            "transition": "transition",
        },
    )

    graph.add_edge("next_question", END)
    graph.add_edge("transition", END)

    return graph


intake_graph = build_intake_graph().compile()
