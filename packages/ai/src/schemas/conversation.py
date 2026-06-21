"""Conversation, messaging, and audit schemas."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
import uuid


class AgentRole(str, Enum):
    USER          = "user"
    ASSISTANT     = "assistant"
    SYSTEM        = "system"
    TOOL          = "tool"
    INTAKE        = "intake_agent"
    ELIGIBILITY   = "eligibility_agent"
    PRIORITIZATION = "prioritization_agent"
    EXPLAINABILITY = "explainability_agent"
    APPLICATION   = "application_copilot"
    ESCALATION    = "escalation_agent"


class ToolCall(BaseModel):
    """LangChain tool call record."""
    tool_name: str
    arguments: dict[str, Any]
    result: Any = None
    error: str | None = None
    duration_ms: int | None = None


class AgentMessage(BaseModel):
    """Standardized message format across all agents."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: AgentRole
    content: str
    intent: str | None = None
    confidence: float | None = Field(None, ge=0.0, le=1.0)
    tool_calls: list[ToolCall] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ConversationTurn(BaseModel):
    """A single user → assistant exchange + all agent activity in between."""
    turn_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_message: AgentMessage
    agent_messages: list[AgentMessage] = Field(default_factory=list)
    final_assistant_message: AgentMessage | None = None
    duration_ms: int | None = None


class AuditEvent(BaseModel):
    """Immutable audit log entry — written for every agent decision."""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = Field(..., description="agent.invoked|tool.called|decision.made|escalation.triggered|etc")
    actor: AgentRole
    citizen_id: str | None = None
    conversation_id: str | None = None
    resource_type: str
    resource_id: str
    payload: dict[str, Any] = Field(default_factory=dict)
    before_state: dict[str, Any] | None = None
    after_state: dict[str, Any] | None = None
    confidence: float | None = None
    is_sensitive: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
