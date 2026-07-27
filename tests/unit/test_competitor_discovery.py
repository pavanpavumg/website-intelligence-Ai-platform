import pytest
import respx

from app.services.competitors import discovery_manager
from app.services.competitors.enums import DiscoveryProvider, DiscoveryStatus
from app.services.competitors.models import CompetitorDiscoveryRequest
from app.services.competitors.providers.models import SearchCandidate
from app.services.competitors.providers.search_provider import MockSearchProvider
from app.services.competitors.validator import CompetitorValidator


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
@respx.mock
async def test_discovery_manager_deduplication():
    from httpx import Response
    # Mock the Tavily search POST endpoint
    respx.post("https://api.tavily.com/search").mock(
        return_value=Response(
            200,
            json={
                "results": [
                    {
                        "title": "Anthropic",
                        "url": "https://anthropic.com",
                        "content": "Enterprise AI assistant platform.",
                        "score": 0.99
                    },
                    {
                        "title": "Google DeepMind",
                        "url": "https://deepmind.google",
                        "content": "Artificial intelligence research.",
                        "score": 0.99
                    },
                    {
                        "title": "Cohere",
                        "url": "https://cohere.com",
                        "content": "Enterprise language models.",
                        "score": 0.99
                    }
                ]
            }
        )
    )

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
    assert result.statistics.rejected == 0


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


@pytest.mark.asyncio
@respx.mock
async def test_tavily_search_provider():
    from unittest.mock import patch
    from httpx import Response
    from pydantic import SecretStr
    import respx
    from app.config import settings
    from app.services.competitors.providers.tavily_search_provider import TavilySearchProvider

    with patch.object(settings, "TAVILY_API_KEY", SecretStr("test-tavily-key")):
        provider = TavilySearchProvider()
        request = CompetitorDiscoveryRequest(
            target_url="https://google.com/",
            max_results=2,
            provider=DiscoveryProvider.SEARCH
        )
        
        mock_route = respx.post("https://api.tavily.com/search").mock(
            return_value=Response(
                200,
                json={
                    "results": [
                        {
                            "title": "Bing",
                            "url": "https://bing.com",
                            "content": "Microsoft search engine",
                            "score": 0.95
                        },
                        {
                            "title": "Yahoo",
                            "url": "https://yahoo.com",
                            "content": "Yahoo search portal",
                            "score": 0.8
                        }
                    ]
                }
            )
        )
        
        response = await provider.search(request)
        
        assert response.success is True
        assert len(response.candidates) == 2
        assert response.candidates[0].title == "Bing"
        assert str(response.candidates[0].url) == "https://bing.com/"
        assert response.candidates[0].snippet == "Microsoft search engine"
        assert response.candidates[1].title == "Yahoo"
        assert mock_route.called
