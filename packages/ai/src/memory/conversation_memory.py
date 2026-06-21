"""Conversation memory with sliding window + rolling summary."""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field
from ..schemas.conversation import AgentMessage, AgentRole


class MemorySummary(BaseModel):
    """A rolling summary of older conversation turns."""
    summary_text: str
    turns_summarized: int
    last_summarized_message_id: str | None = None
    key_facts: list[str] = Field(default_factory=list, description="Extracted durable facts about the citizen")


class ConversationMemory:
    """
    Two-tier conversation memory:
    - Short-term: last N messages kept verbatim.
    - Long-term: older turns summarized into MemorySummary.

    Designed for LangGraph state — serializes cleanly to JSON.
    """

    def __init__(
        self,
        short_term_window: int = 12,
        summarize_threshold: int = 20,
    ):
        self.short_term_window = short_term_window
        self.summarize_threshold = summarize_threshold
        self.messages: list[AgentMessage] = []
        self.summary: MemorySummary | None = None

    def add_message(self, message: AgentMessage) -> None:
        self.messages.append(message)

    def recent_messages(self, n: int | None = None) -> list[AgentMessage]:
        """Get the last n messages (defaults to short_term_window)."""
        return self.messages[-(n or self.short_term_window):]

    def should_summarize(self) -> bool:
        return len(self.messages) > self.summarize_threshold

    def messages_to_summarize(self) -> list[AgentMessage]:
        """Older messages that should be folded into the summary."""
        if not self.should_summarize():
            return []
        keep_recent = self.short_term_window
        return self.messages[:-keep_recent] if len(self.messages) > keep_recent else []

    def apply_summary(self, summary: MemorySummary) -> None:
        """Replace older messages with their summary."""
        keep_recent = self.short_term_window
        self.messages = self.messages[-keep_recent:]
        self.summary = summary

    def context_for_llm(self) -> dict[str, Any]:
        """Produce the context dict to pass into an agent invocation."""
        return {
            "summary": self.summary.summary_text if self.summary else None,
            "key_facts": self.summary.key_facts if self.summary else [],
            "recent_messages": [
                {"role": m.role.value, "content": m.content}
                for m in self.recent_messages()
            ],
        }

    def last_user_message(self) -> AgentMessage | None:
        for m in reversed(self.messages):
            if m.role == AgentRole.USER:
                return m
        return None

    def serialize(self) -> dict[str, Any]:
        return {
            "messages": [m.model_dump(mode="json") for m in self.messages],
            "summary": self.summary.model_dump(mode="json") if self.summary else None,
            "short_term_window": self.short_term_window,
            "summarize_threshold": self.summarize_threshold,
        }

    @classmethod
    def deserialize(cls, data: dict[str, Any]) -> "ConversationMemory":
        mem = cls(
            short_term_window=data.get("short_term_window", 12),
            summarize_threshold=data.get("summarize_threshold", 20),
        )
        mem.messages = [AgentMessage(**m) for m in data.get("messages", [])]
        if data.get("summary"):
            mem.summary = MemorySummary(**data["summary"])
        return mem
