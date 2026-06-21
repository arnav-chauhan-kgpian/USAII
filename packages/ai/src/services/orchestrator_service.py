"""High-level orchestrator service used by FastAPI."""
from __future__ import annotations

import logging
from typing import Any

from ..graphs import orchestrator_graph, OrchestratorState
from .rag_service import RAGService

logger = logging.getLogger(__name__)


class OrchestratorService:
    """
    High-level service that wires the orchestrator graph to the rest of the system.

    Responsibilities:
    - Hydrate graph state from DB (citizen_profile, conversation history).
    - Pre-fetch candidate programs + retrieved rules via RAG before invoking graph.
    - Execute the graph (with persistence via LangGraph checkpointer).
    - Persist final state changes back to DB.
    - Stream tokens to the API layer.
    """

    def __init__(self, rag: RAGService | None = None):
        self.rag = rag or RAGService()

    async def invoke(
        self,
        user_message: str,
        conversation_id: str,
        citizen_id: str,
        existing_profile: dict[str, Any] | None = None,
        user_requested_human: bool = False,
    ) -> OrchestratorState:
        """Run the orchestrator for a single conversation turn."""
        # 1. Build initial state
        state: OrchestratorState = {
            "user_message": user_message,
            "conversation_id": conversation_id,
            "citizen_id": citizen_id,
            "citizen_profile": existing_profile or {},
            "user_requested_human": user_requested_human,
            "messages": [{"role": "user", "content": user_message}],
            "audit_events": [],
        }

        # 2. Pre-fetch candidate programs + rules via RAG (so eligibility node has them)
        profile_summary = self._summarize_profile_for_rag(existing_profile or {})
        if profile_summary:
            programs = await self.rag.find_relevant_programs(
                profile_summary,
                state_code=(existing_profile or {}).get("state_of_residence"),
                top_k=15,
            )
            rules: dict[str, list[dict]] = {}
            for prog in programs:
                rules[prog["program_code"]] = await self.rag.retrieve_rules(
                    program_code=prog["program_code"],
                    profile_summary=profile_summary,
                    top_k=12,
                )
            state["candidate_programs"] = programs
            state["retrieved_rules"] = rules

        # 3. Invoke the graph
        config = {"configurable": {"thread_id": conversation_id}}
        try:
            final_state = await orchestrator_graph.ainvoke(state, config=config)
        except Exception as e:
            logger.exception("orchestrator.invoke.failure")
            state["error"] = str(e)
            state["final_message"] = (
                "I ran into an issue processing your request. Let me try again, "
                "or you can ask to speak with a human case worker."
            )
            return state

        return final_state

    @staticmethod
    def _summarize_profile_for_rag(profile: dict[str, Any]) -> str:
        """Build a natural-language summary of the profile for embedding."""
        if not profile:
            return ""
        parts: list[str] = []
        if profile.get("state_of_residence"):    parts.append(f"State: {profile['state_of_residence']}")
        if profile.get("household_size"):        parts.append(f"household of {profile['household_size']}")
        if profile.get("annual_income") is not None: parts.append(f"annual income ${profile['annual_income']:.0f}")
        if profile.get("income_type"):           parts.append(f"income type: {profile['income_type']}")
        if profile.get("has_children"):          parts.append("has children")
        if profile.get("is_pregnant"):           parts.append("pregnant")
        if profile.get("is_disabled"):           parts.append("has a disability")
        if profile.get("is_veteran"):            parts.append("veteran")
        if profile.get("housing_status"):        parts.append(f"housing: {profile['housing_status']}")
        if profile.get("citizenship_status"):    parts.append(f"citizenship: {profile['citizenship_status']}")
        return ", ".join(parts)
