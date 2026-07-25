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
    """Raised when the configured LLM provider fails."""


class LLMProvider(ABC):
    """
    Base interface for every LLM provider.
    """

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
