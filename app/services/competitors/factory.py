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
            # Still on the mock until a real hybrid (search + LLM
            # re-ranking) implementation exists.
            return MockSearchProvider()

        if provider == DiscoveryProvider.LLM:
            return MockSearchProvider()

        raise ValueError(
            f"Unsupported provider: {provider}"
        )
