"""
LLM abstraction.
"""

from abc import ABC, abstractmethod


class BaseCompetitorLLM(ABC):

    @abstractmethod
    async def validate(
        self,
        target: str,
        candidates: list[dict],
    ) -> dict:
        """
        Validate competitors.

        Returns parsed JSON.
        """


class MockCompetitorLLM(BaseCompetitorLLM):

    async def validate(
        self,
        target: str,
        candidates: list[dict],
    ) -> dict:

        return {
            "competitors": [
                {
                    "name": c["name"],
                    "domain": c["domain"],
                    "type": "direct",
                    "confidence": 0.90,
                    "description": c["description"],
                }
                for c in candidates
            ]
        }
