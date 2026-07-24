"""
Development search provider.

Replace this implementation with Tavily, SerpAPI,
Google Custom Search, or Brave Search later.
"""

from time import perf_counter

from ..models import CompetitorDiscoveryRequest
from .base import BaseSearchProvider
from .models import SearchCandidate, SearchResponse


class MockSearchProvider(BaseSearchProvider):
    """
    Returns deterministic competitors for development.
    """

    @property
    def provider_name(self) -> str:
        return "mock-search"

    async def search(
        self,
        request: CompetitorDiscoveryRequest,
    ) -> SearchResponse:

        start = perf_counter()

        candidates = [
            SearchCandidate(
                title="Anthropic",
                url="https://anthropic.com",
                snippet="Enterprise AI assistant platform.",
                rank=1,
            ),
            SearchCandidate(
                title="Google DeepMind",
                url="https://deepmind.google",
                snippet="Artificial intelligence research.",
                rank=2,
            ),
            SearchCandidate(
                title="Cohere",
                url="https://cohere.com",
                snippet="Enterprise language models.",
                rank=3,
            ),
        ]

        return SearchResponse(
            query=str(request.target_url),
            provider=self.provider_name,
            duration_seconds=perf_counter() - start,
            candidates=candidates,
            success=True,
        )
