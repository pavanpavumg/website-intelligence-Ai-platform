import pytest

from app.services.competitors import discovery_manager
from app.services.competitors.models import CompetitorDiscoveryRequest
from app.services.competitors.enums import DiscoveryProvider, DiscoveryStatus
from app.services.competitors.providers.search_provider import MockSearchProvider
from app.services.competitors.validator import CompetitorValidator
from app.services.competitors.providers.models import SearchCandidate


@pytest.mark.asyncio
async def test_mock_search_provider():
    provider = MockSearchProvider()
    request = CompetitorDiscoveryRequest(
        target_url="https://google.com/",
        max_results=5,
        provider=DiscoveryProvider.SEARCH
    )
    response = await provider.search(request)
    assert response.success is True
    assert len(response.candidates) == 3
    assert response.candidates[0].title == "Anthropic"


@pytest.mark.asyncio
async def test_discovery_manager_deduplication():
    # Target URL host is deepmind.google. It should filter out Google DeepMind!
    request = CompetitorDiscoveryRequest(
        target_url="https://deepmind.google/",
        max_results=5,
        provider=DiscoveryProvider.HYBRID
    )
    
    result = await discovery_manager.discover(request)
    
    assert result.status == DiscoveryStatus.SUCCESS
    # Anthropic and Cohere should be left; Google DeepMind should be rejected since it is the target host
    assert len(result.competitors) == 2
    assert any(c.name == "Anthropic" for c in result.competitors)
    assert not any(c.name == "Google DeepMind" for c in result.competitors)
    assert result.statistics.rejected == 1


@pytest.mark.asyncio
async def test_competitor_validator():
    validator = CompetitorValidator()
    candidates = [
        SearchCandidate(
            title="Anthropic",
            url="https://anthropic.com",
            snippet="Enterprise AI",
            rank=1,
        ),
        SearchCandidate(
            title="Anthropic",
            url="https://anthropic.com",
            snippet="Enterprise AI duplicate",
            rank=2,
        ),
        SearchCandidate(
            title="Google DeepMind",
            url="https://deepmind.google",
            snippet="AI research",
            rank=3,
        ),
    ]

    competitors = await validator.validate("deepmind.google", candidates)
    # The duplicate anthropic should be removed, deepmind.google should be filtered out
    assert len(competitors) == 1
    assert competitors[0].name == "Anthropic"
