"""Sentinel — Multi-Agent Intelligence Layer."""
from .agents import (
    IntakeAgent, EligibilityAgent, PrioritizationAgent,
    ExplainabilityAgent, ApplicationCopilotAgent, EscalationAgent,
    BaseAgent, AgentExecutionError,
)
from .graphs import OrchestratorState, orchestrator_graph, build_orchestrator_graph
from .services import OrchestratorService, stream_orchestrator_run, RAGService
from .memory import ConversationMemory, MemorySummary, get_checkpointer
from .schemas import (
    CitizenProfile, CitizenProfileDelta,
    EligibilityResult, EligibilityDecision, BenefitProgramRanking,
    Explanation, ApplicationChecklist,
    EscalationPackage, ReviewPriority, EscalationReason,
    AgentMessage, AgentRole, AuditEvent,
)

__version__ = "0.1.0"

__all__ = [
    # Agents
    "IntakeAgent", "EligibilityAgent", "PrioritizationAgent",
    "ExplainabilityAgent", "ApplicationCopilotAgent", "EscalationAgent",
    "BaseAgent", "AgentExecutionError",
    # Graph
    "OrchestratorState", "orchestrator_graph", "build_orchestrator_graph",
    # Services
    "OrchestratorService", "stream_orchestrator_run", "RAGService",
    # Memory
    "ConversationMemory", "MemorySummary", "get_checkpointer",
    # Schemas
    "CitizenProfile", "CitizenProfileDelta",
    "EligibilityResult", "EligibilityDecision", "BenefitProgramRanking",
    "Explanation", "ApplicationChecklist",
    "EscalationPackage", "ReviewPriority", "EscalationReason",
    "AgentMessage", "AgentRole", "AuditEvent",
]
