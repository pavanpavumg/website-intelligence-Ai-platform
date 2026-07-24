from __future__ import annotations

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """
    Base interface for every LLM provider.
    """

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
    ) -> str:
        """
        Generate text.
        """

    @abstractmethod
    async def health_check(
        self,
    ) -> bool:
        """
        Verify provider availability.
        """
