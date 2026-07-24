"""
Abstract search provider.
"""

from abc import ABC, abstractmethod

from ..models import CompetitorDiscoveryRequest
from .models import SearchResponse


class BaseSearchProvider(ABC):
    """
    Contract implemented by every search provider.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider name."""

    @abstractmethod
    async def search(
        self,
        request: CompetitorDiscoveryRequest,
    ) -> SearchResponse:
        """
        Search for candidate competitors.

        Returns raw search candidates only.
        No validation or ranking should happen here.
        """
