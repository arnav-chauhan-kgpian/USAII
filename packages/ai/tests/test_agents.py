"""Agent unit tests — mock OpenAI to test agent orchestration."""
from unittest.mock import MagicMock, AsyncMock
import pytest

from src.agents.intake_agent import IntakeAgent, IntakeAgentOutput
from src.agents.eligibility_agent import EligibilityAgent, EligibilityAgentOutput
from src.agents.escalation_agent import EscalationAgent
from src.schemas.citizen import CitizenProfileDelta, CitizenshipStatus, IncomeType
from src.schemas.eligibility import EligibilityDecision
from src.schemas.escalation import ReviewPriority, EscalationReason


def _mock_completion(parsed_output):
    """Build a mock OpenAI completion that returns a parsed Pydantic object."""
    message = MagicMock()
    message.parsed = parsed_output
    choice = MagicMock()
    choice.message = message
    completion = MagicMock()
    completion.choices = [choice]
    completion.usage = MagicMock(prompt_tokens=500, completion_tokens=200, total_tokens=700)
    return completion


# ─── Intake Agent ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_intake_agent_extracts_delta(mock_openai_client, empty_profile):
    agent = IntakeAgent(client=mock_openai_client)
    fake_output = IntakeAgentOutput(
        message_to_citizen="I'm sorry to hear about the job loss. Are you currently receiving unemployment?",
        profile_delta=CitizenProfileDelta(
            state_of_residence="CA",
            number_of_children=2,
            income_type=IncomeType.UNEMPLOYED,
            extraction_confidence=0.9,
        ),
        next_question_intent="income_amount",
        detected_contradictions=[],
        intake_complete=False,
        rationale="User mentioned job loss + 2 kids + California.",
    )
    mock_openai_client.beta.chat.completions.parse.return_value = _mock_completion(fake_output)

    result = await agent.run(
        user_message="I lost my job 2 months ago and I have 2 kids in California.",
        current_profile=empty_profile,
        recent_history=[],
    )
    assert result.profile_delta.state_of_residence == "CA"
    assert result.profile_delta.number_of_children == 2
    assert result.intake_complete is False
    assert mock_openai_client.beta.chat.completions.parse.called


@pytest.mark.asyncio
async def test_intake_agent_validation_retry(mock_openai_client, empty_profile):
    """When first call returns invalid, agent retries with error feedback."""
    bad = _mock_completion(None)
    good_output = IntakeAgentOutput(
        message_to_citizen="What state do you live in?",
        profile_delta=CitizenProfileDelta(),
        intake_complete=False,
        rationale="No info extracted from greeting.",
    )
    good = _mock_completion(good_output)
    mock_openai_client.beta.chat.completions.parse.side_effect = [bad, good]
    agent = IntakeAgent(client=mock_openai_client)

    result = await agent.run(user_message="hello", current_profile=empty_profile)
    assert mock_openai_client.beta.chat.completions.parse.call_count == 2
    assert result.intake_complete is False


# ─── Eligibility Agent ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_eligibility_agent_evaluates_programs(
    mock_openai_client, jane_profile, snap_eligible_result,
):
    fake_output = EligibilityAgentOutput(
        results=[snap_eligible_result],
        overall_confidence=0.94,
        programs_eligible_count=1,
        programs_ineligible_count=0,
        programs_partially_eligible_count=0,
        programs_insufficient_data_count=0,
        requires_human_review=False,
    )
    mock_openai_client.beta.chat.completions.parse.return_value = _mock_completion(fake_output)

    agent = EligibilityAgent(client=mock_openai_client)
    result = await agent.run(
        citizen_profile=jane_profile,
        candidate_programs=[{
            "program_code": "SNAP", "program_name": "SNAP", "agency": "USDA", "level": "federal",
        }],
        retrieved_rules={"SNAP": []},
    )
    assert result.results[0].decision == EligibilityDecision.ELIGIBLE
    assert result.results[0].confidence == 0.94
    assert result.requires_human_review is False


# ─── Escalation Agent (deterministic logic) ──────────────────────────────────

def test_should_escalate_low_confidence(snap_eligible_result, jane_profile):
    snap_eligible_result.confidence = 0.55
    should, reasons = EscalationAgent.should_escalate(snap_eligible_result, jane_profile)
    assert should is True
    assert EscalationReason.LOW_CONFIDENCE in reasons


def test_should_not_escalate_high_confidence(snap_eligible_result, jane_profile):
    should, reasons = EscalationAgent.should_escalate(snap_eligible_result, jane_profile)
    assert should is False
    assert reasons == []


def test_should_escalate_on_contradictions(snap_eligible_result, borderline_profile):
    should, reasons = EscalationAgent.should_escalate(snap_eligible_result, borderline_profile)
    assert should is True
    assert EscalationReason.CONFLICTING_INFORMATION in reasons


def test_should_escalate_user_requested(snap_eligible_result, jane_profile):
    should, reasons = EscalationAgent.should_escalate(
        snap_eligible_result, jane_profile, user_requested=True,
    )
    assert should is True
    assert EscalationReason.USER_REQUESTED in reasons


def test_classify_priority_urgent_under_40():
    priority = EscalationAgent.classify_priority(
        [EscalationReason.LOW_CONFIDENCE], confidence=0.35,
    )
    assert priority == ReviewPriority.URGENT


def test_classify_priority_high_for_conflicts():
    priority = EscalationAgent.classify_priority(
        [EscalationReason.CONFLICTING_INFORMATION], confidence=0.65,
    )
    assert priority == ReviewPriority.HIGH


def test_classify_priority_medium_default():
    priority = EscalationAgent.classify_priority(
        [EscalationReason.LOW_CONFIDENCE], confidence=0.65,
    )
    assert priority == ReviewPriority.MEDIUM
