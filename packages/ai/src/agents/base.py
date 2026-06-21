"""Base agent class — shared retry, logging, structured-output execution."""
from __future__ import annotations

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

from openai import AsyncOpenAI, APIError, APITimeoutError, RateLimitError
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)


class AgentExecutionError(Exception):
    """Raised when an agent fails after retries."""

    def __init__(self, agent_name: str, original_error: Exception, attempts: int):
        self.agent_name = agent_name
        self.original_error = original_error
        self.attempts = attempts
        super().__init__(
            f"{agent_name} failed after {attempts} attempts: {type(original_error).__name__}: {original_error}"
        )


TOutput = TypeVar("TOutput", bound=BaseModel)


class BaseAgent(ABC, Generic[TOutput]):
    """
    Base class for all agents.

    Provides:
    - Structured output via Pydantic + GPT-4.1 response_format.
    - Exponential backoff retry on transient errors (rate limits, timeouts).
    - Validation retry: if Pydantic validation fails, re-prompt with the error.
    - Latency & token accounting for audit.
    """

    name: str = "base_agent"
    model: str = "gpt-4.1"
    temperature: float = 0.1
    max_tokens: int = 4096
    max_retries: int = 3
    max_validation_retries: int = 2
    output_schema: type[BaseModel]

    def __init__(self, client: AsyncOpenAI | None = None):
        self.client = client or AsyncOpenAI()
        self._last_usage: dict[str, int] = {}
        self._last_latency_ms: int = 0

    @abstractmethod
    def system_prompt(self) -> str:
        """Return the system prompt for this agent."""

    @abstractmethod
    async def build_user_message(self, **kwargs: Any) -> str:
        """Build the user message from the input arguments."""

    async def run(self, **kwargs: Any) -> TOutput:
        """
        Execute the agent end-to-end with retries and structured output.

        Returns a validated Pydantic instance of self.output_schema.
        """
        user_message = await self.build_user_message(**kwargs)
        messages = [
            {"role": "system", "content": self.system_prompt()},
            {"role": "user", "content": user_message},
        ]

        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                start = time.monotonic()
                result = await self._invoke_with_validation(messages)
                self._last_latency_ms = int((time.monotonic() - start) * 1000)
                logger.info(
                    "agent.success",
                    extra={"agent": self.name, "attempt": attempt, "latency_ms": self._last_latency_ms},
                )
                return result

            except (RateLimitError, APITimeoutError, APIError) as e:
                last_error = e
                backoff = min(2 ** attempt, 30)
                logger.warning(
                    "agent.transient_error",
                    extra={"agent": self.name, "attempt": attempt, "backoff_s": backoff, "error": str(e)},
                )
                await asyncio.sleep(backoff)

            except ValidationError as e:
                last_error = e
                logger.error(
                    "agent.validation_failure",
                    extra={"agent": self.name, "attempt": attempt, "error": str(e)},
                )
                if attempt < self.max_retries:
                    messages.append({
                        "role": "user",
                        "content": (
                            "Your previous response failed schema validation. "
                            f"Errors:\n{e}\n\nPlease retry, producing valid JSON matching the schema exactly."
                        ),
                    })

            except Exception as e:
                last_error = e
                logger.exception("agent.unexpected_error", extra={"agent": self.name, "attempt": attempt})
                break

        raise AgentExecutionError(self.name, last_error or RuntimeError("unknown"), attempt)

    async def _invoke_with_validation(self, messages: list[dict[str, Any]]) -> TOutput:
        """Single OpenAI invocation with structured output, validated through Pydantic."""
        response = await self.client.beta.chat.completions.parse(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            response_format=self.output_schema,
        )
        if response.usage:
            self._last_usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }
        parsed = response.choices[0].message.parsed
        if parsed is None:
            raise ValidationError.from_exception_data("parsed_none", [])
        return parsed  # type: ignore[return-value]

    @property
    def last_usage(self) -> dict[str, int]:
        return self._last_usage

    @property
    def last_latency_ms(self) -> int:
        return self._last_latency_ms
