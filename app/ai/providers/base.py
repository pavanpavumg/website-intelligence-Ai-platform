from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(slots=True)
class LLMResponse:
    text: str
    model: str
    provider: str
    latency_ms: int


class LLMProviderError(Exception):
    """
    Raised when a configured LLM provider fails.

    `provider_name` and `cause` are optional so this stays compatible
    with any existing `raise LLMProviderError("message")` call sites
    in gemini_provider.py / openai_provider.py - only the factory
    (which now wraps construction/call failures) needs to pass them.
    """

    def __init__(
        self, message: str, *, provider_name: str | None = None, cause: Exception | None = None
    ) -> None:
        self.provider_name = provider_name
        self.cause = cause
        super().__init__(f"[{provider_name}] {message}" if provider_name else message)


class LLMProvider(ABC):
    """
    Base interface for every LLM provider.
    """

    provider_name: str

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
    ) -> LLMResponse:
        """
        Generate text response.
        """

    @abstractmethod
    async def health_check(
        self,
    ) -> bool:
        """
        Verify provider availability.
        """
