"""Streaming helper — yields SSE-formatted events from the orchestrator graph."""
from __future__ import annotations

import json
from typing import AsyncGenerator
from ..graphs import orchestrator_graph


async def stream_orchestrator_run(
    state: dict,
    conversation_id: str,
) -> AsyncGenerator[str, None]:
    """
    Stream graph execution events as SSE.

    Frontend consumes:
        data: {"type": "node_start", "node": "intake"}
        data: {"type": "node_complete", "node": "intake", "delta": {...}}
        data: {"type": "token", "content": "I "}      ← for streamed assistant text
        data: {"type": "complete", "state": {...}}    ← final state
        data: {"type": "error", "error": "..."}
    """
    config = {"configurable": {"thread_id": conversation_id}}

    try:
        async for event in orchestrator_graph.astream_events(state, config=config, version="v2"):
            kind = event["event"]
            name = event.get("name", "")

            if kind == "on_chain_start" and name in ("intake", "eligibility", "prioritization",
                                                    "explainability", "application", "escalate"):
                yield _sse({"type": "node_start", "node": name})

            elif kind == "on_chain_end" and name in ("intake", "eligibility", "prioritization",
                                                    "explainability", "application", "escalate"):
                output = event.get("data", {}).get("output", {})
                yield _sse({
                    "type": "node_complete",
                    "node": name,
                    "delta": _summarize_delta(output),
                })

            elif kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and getattr(chunk, "content", None):
                    yield _sse({"type": "token", "content": chunk.content})

        # Get the final state
        final_state = await orchestrator_graph.aget_state(config)
        yield _sse({
            "type": "complete",
            "state": _serialize_final_state(final_state.values if final_state else {}),
        })

    except Exception as e:
        yield _sse({"type": "error", "error": str(e)})


def _sse(payload: dict) -> str:
    """Format a single SSE event."""
    return f"data: {json.dumps(payload)}\n\n"


def _summarize_delta(node_output: dict) -> dict:
    """Extract just the user-relevant changes from a node's output."""
    relevant_keys = (
        "final_message", "intake_complete", "profile_completeness_pct",
        "eligibility_results", "ranking", "explanations", "application_checklists",
        "escalation_package", "requires_escalation",
    )
    return {k: node_output[k] for k in relevant_keys if k in node_output}


def _serialize_final_state(state: dict) -> dict:
    """Strip large fields from the final state for client transport."""
    if not state:
        return {}
    return {
        "final_message": state.get("final_message"),
        "intake_complete": state.get("intake_complete"),
        "profile_completeness_pct": state.get("profile_completeness_pct"),
        "eligibility_results": state.get("eligibility_results", []),
        "ranking": state.get("ranking"),
        "explanations": state.get("explanations", []),
        "application_checklists": state.get("application_checklists", []),
        "escalation_package": state.get("escalation_package"),
        "requires_escalation": state.get("requires_escalation", False),
        "error": state.get("error"),
    }
