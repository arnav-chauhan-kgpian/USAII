"""Orchestrator graph routing & integration tests."""
from src.graphs.orchestrator_graph import route_after_router, route_after_escalation_check


def test_routes_to_intake_when_profile_incomplete():
    state = {"intake_complete": False}
    assert route_after_router(state) == "intake"


def test_routes_to_eligibility_after_intake():
    state = {"intake_complete": True, "eligibility_results": []}
    assert route_after_router(state) == "eligibility"


def test_routes_to_prioritization_after_eligibility():
    state = {
        "intake_complete": True,
        "eligibility_results": [{"program_code": "SNAP"}],
        "ranking": None,
    }
    assert route_after_router(state) == "prioritization"


def test_routes_to_explainability_after_ranking():
    state = {
        "intake_complete": True,
        "eligibility_results": [{"program_code": "SNAP"}],
        "ranking": {"rankings": []},
        "explanations": [],
    }
    assert route_after_router(state) == "explainability"


def test_routes_to_application_after_explainability():
    state = {
        "intake_complete": True,
        "eligibility_results": [{"program_code": "SNAP"}],
        "ranking": {"rankings": []},
        "explanations": [{"program_code": "SNAP"}],
        "application_checklists": [],
    }
    assert route_after_router(state) == "application"


def test_routes_to_final_when_everything_done():
    state = {
        "intake_complete": True,
        "eligibility_results": [{"program_code": "SNAP"}],
        "ranking": {"rankings": []},
        "explanations": [{}],
        "application_checklists": [{}],
    }
    assert route_after_router(state) == "final"


def test_escalation_routing_escalates():
    state = {"requires_escalation": True}
    assert route_after_escalation_check(state) == "escalate"


def test_escalation_routing_skips_when_high_confidence():
    state = {"requires_escalation": False}
    assert route_after_escalation_check(state) == "final"
