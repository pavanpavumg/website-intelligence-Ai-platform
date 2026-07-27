"""
Competitor search provider factory.
"""

from .enums import DiscoveryProvider
from .providers import BaseSearchProvider, MockSearchProvider
from .providers.tavily_search_provider import TavilySearchProvider


class DiscoveryProviderFactory:
    """
    Creates competitor discovery providers.
    """

    @staticmethod
    def create(
        provider: DiscoveryProvider,
    ) -> BaseSearchProvider:

        if provider == DiscoveryProvider.SEARCH:
            return TavilySearchProvider()

        if provider == DiscoveryProvider.HYBRID:
            # CompetitorDiscoveryRequest.provider defaults to HYBRID —
            # so every request that doesn't explicitly set
            # provider="search" lands here. Route it to the real
            # provider too, not the mock, until a distinct hybrid
            # (search + LLM re-ranking) implementation exists.
            return TavilySearchProvider()

        if provider == DiscoveryProvider.LLM:
            return MockSearchProvider()

        raise ValueError(
            f"Unsupported provider: {provider}"
        )
