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
        provider=DiscoveryProvider.SEARCH,
    )
    response = await provider.search(request)
    assert response.success is True
    assert len(response.candidates) == 3
    assert response.candidates[0].title == "Anthropic"


@pytest.mark.asyncio
@respx.mock
async def test_discovery_manager_deduplication():
    from unittest.mock import AsyncMock, patch
    from httpx import Response

    # Mock BusinessClassifier to avoid outgoing HTTP/LLM calls
    with patch(
        "app.services.competitors.providers.tavily_search_provider.BusinessClassifier"
    ) as mock_cls:
        mock_instance = AsyncMock()
        mock_instance.classify.return_value = None
        mock_cls.return_value = mock_instance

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
                            "score": 0.99,
                        },
                        {
                            "title": "Google DeepMind",
                            "url": "https://deepmind.google",
                            "content": "Artificial intelligence research.",
                            "score": 0.99,
                        },
                        {
                            "title": "Cohere",
                            "url": "https://cohere.com",
                            "content": "Enterprise language models.",
                            "score": 0.99,
                        },
                    ]
                },
            )
        )

        # Target URL host is deepmind.google. It should filter out Google DeepMind!
        request = CompetitorDiscoveryRequest(
            target_url="https://deepmind.google/",
            max_results=5,
            provider=DiscoveryProvider.HYBRID,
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
    from unittest.mock import AsyncMock, patch
    from httpx import Response
    from pydantic import SecretStr
    import respx
    from app.config import settings
    from app.services.competitors.providers.tavily_search_provider import (
        TavilySearchProvider,
    )

    with (
        patch.object(settings, "TAVILY_API_KEY", SecretStr("test-tavily-key")),
        patch(
            "app.services.competitors.providers.tavily_search_provider.BusinessClassifier"
        ) as mock_cls,
    ):
        mock_instance = AsyncMock()
        mock_instance.classify.return_value = None
        mock_cls.return_value = mock_instance

        provider = TavilySearchProvider()
        request = CompetitorDiscoveryRequest(
            target_url="https://google.com/",
            max_results=2,
            provider=DiscoveryProvider.SEARCH,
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
                            "score": 0.95,
                        },
                        {
                            "title": "Yahoo",
                            "url": "https://yahoo.com",
                            "content": "Yahoo search portal",
                            "score": 0.8,
                        },
                    ]
                },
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


@pytest.mark.asyncio
async def test_gemini_competitor_llm():
    import json
    from unittest.mock import AsyncMock
    from app.ai.providers.base import LLMResponse
    from app.services.competitors.providers.business_classifier import BusinessProfile
    from app.services.competitors.llm import GeminiCompetitorLLM

    mock_provider = AsyncMock()
    mock_classifier = AsyncMock()

    mock_classifier.classify.return_value = BusinessProfile(
        company_name="Groww",
        industry="FinTech",
        sub_industry="online stock broking platform",
        business_model="B2C Brokerage",
        target_audience="Retail Investors",
        country="India",
    )
    mock_provider.generate.return_value = LLMResponse(
        text=json.dumps(
            {
                "competitors": [
                    {
                        "name": "Zerodha",
                        "domain": "https://zerodha.com",
                        "type": "direct",
                        "confidence": 0.99,
                        "description": "India's largest discount broker.",
                        "reason": "Direct discount broker alternative.",
                    }
                ]
            }
        ),
        model="test-gemini-model",
        provider="gemini",
        latency_ms=100,
    )

    llm_validator = GeminiCompetitorLLM(
        provider=mock_provider, classifier=mock_classifier
    )
    result = await llm_validator.validate(
        target="groww.in",
        candidates=[
            {
                "name": "Zerodha Report",
                "domain": "https://zerodha.com",
                "description": "Zerodha info",
            }
        ],
    )

    assert "competitors" in result
    assert len(result["competitors"]) == 1
    assert result["competitors"][0]["name"] == "Zerodha"
    assert result["competitors"][0]["type"] == "direct"
    assert result["competitors"][0]["reason"] == "Direct discount broker alternative."

    # Test fallback flow when provider throws exception
    mock_provider.generate.side_effect = Exception("API rate limit error")
    fallback_result = await llm_validator.validate(
        target="groww.in",
        candidates=[
            {
                "name": "Zerodha Report",
                "domain": "https://zerodha.com",
                "description": "Zerodha info",
            }
        ],
    )
    assert len(fallback_result["competitors"]) == 1
    assert fallback_result["competitors"][0]["name"] == "Zerodha Report"
    assert (
        fallback_result["competitors"][0]["reason"]
        == "Fallback: Default mapping from raw search results."
    )


def test_tavily_query_builder():
    from app.services.competitors.providers.business_classifier import BusinessProfile
    from app.services.competitors.providers.tavily_search_provider import (
        TavilySearchProvider,
    )

    provider = TavilySearchProvider(api_key="dummy-key")
    profile = BusinessProfile(
        company_name="Tez Health",
        industry="Healthcare",
        sub_industry="On-Demand Home Healthcare Services",
        business_model="B2C Pay-per-visit care",
        target_audience="Home patients",
        country="India",
    )

    queries = provider._generate_queries(profile, "https://tez.health", "tez.health")

    assert "Top Healthcare companies in India" in queries
    assert "Best On-Demand Home Healthcare Services startups" in queries
    assert "Alternatives to B2C Pay-per-visit care" in queries
    assert "Companies similar to Tez Health" in queries
    assert "Top providers offering On-Demand Home Healthcare Services" in queries
    # Asserting that the mock query builder returns exactly 5 queries and no duplicates
    assert len(queries) == 5


@pytest.mark.asyncio
async def test_competitor_validator_filtering():
    from unittest.mock import AsyncMock
    from app.services.competitors.validator import CompetitorValidator
    from app.services.competitors.providers.models import SearchCandidate

    validator = CompetitorValidator()

    # Mock the LLM validate method to return a dummy structure
    mock_llm = AsyncMock()
    mock_llm.validate.return_value = {
        "competitors": [
            {
                "name": "Clean Competitor",
                "domain": "https://competitor.com",
                "type": "direct",
                "confidence": 0.95,
                "description": "A direct competitor.",
            }
        ]
    }
    validator.llm = mock_llm

    candidates = [
        SearchCandidate(
            title="Wikipedia Article",
            url="https://en.wikipedia.org/wiki/Tez",
            snippet="Wiki",
            rank=1,
        ),
        SearchCandidate(
            title="G2 review",
            url="https://g2.com/products/competitor",
            snippet="G2",
            rank=2,
        ),
        SearchCandidate(
            title="Medium blog",
            url="https://medium.com/my-blog/report",
            snippet="Blog",
            rank=3,
        ),
        SearchCandidate(
            title="Care24 Blog",
            url="https://care24.com/blog/care-services",
            snippet="Company Blog",
            rank=4,
        ),
        SearchCandidate(
            title="Clean Competitor",
            url="https://competitor.com",
            snippet="Valid Company",
            rank=5,
        ),
        SearchCandidate(
            title="Clean Competitor Dup",
            url="https://competitor.com/about",
            snippet="Valid Company Dup",
            rank=6,
        ),
    ]

    competitors = await validator.validate(
        target="https://target.com", candidates=candidates
    )

    # Verify that only the clean competitor is sent to the LLM (deduplicated by domain)
    assert len(competitors) == 1
    assert competitors[0].name == "Clean Competitor"

    # Check what was passed to mock_llm.validate
    call_args = mock_llm.validate.call_args[0][1]
    assert len(call_args) == 1
    assert call_args[0]["domain"] == "https://competitor.com/"


@pytest.mark.asyncio
async def test_competitor_validator_ranking():
    from unittest.mock import AsyncMock
    from app.services.competitors.validator import CompetitorValidator
    from app.services.competitors.providers.models import SearchCandidate
    from app.services.competitors.providers.business_classifier import BusinessProfile

    validator = CompetitorValidator()

    # Mock the LLM validate method to return two competitors
    mock_llm = AsyncMock()
    mock_llm._classifier.classify.return_value = BusinessProfile(
        company_name="Tez Health",
        industry="Healthcare",
        sub_industry="On-Demand Home Healthcare",
        business_model="B2C pay per visit",
        target_audience="home patients",
        country="India",
    )
    mock_llm.validate.return_value = {
        "competitors": [
            {
                "name": "Weak Competitor",
                "domain": "https://us-broker.com",
                "type": "indirect",
                "confidence": 0.8,
                "description": "US wealth advisor",
                "industry": "Finance",
                "sub_industry": "Wealth management",
                "business_model": "Advisory B2B",
                "country": "United States",
            },
            {
                "name": "Strong Competitor",
                "domain": "https://portea-mimic.com",
                "type": "direct",
                "confidence": 0.95,
                "description": "Home nurse care India",
                "industry": "Healthcare",
                "sub_industry": "On-Demand Home Healthcare Services",
                "business_model": "B2C Pay per visit nursing",
                "country": "India",
            },
        ]
    }
    validator.llm = mock_llm

    candidates = [
        SearchCandidate(
            title="Portea Mimic",
            url="https://portea-mimic.com",
            snippet="Valid",
            rank=1,
        ),
        SearchCandidate(
            title="US Broker", url="https://us-broker.com", snippet="Valid", rank=2
        ),
    ]

    competitors = await validator.validate(
        target="https://tez.health", candidates=candidates
    )

    # Strong competitor has higher profile similarity with Tez Health and must be ranked first!
    assert len(competitors) == 2
    assert competitors[0].name == "Strong Competitor"
    assert competitors[1].name == "Weak Competitor"


@pytest.mark.asyncio
async def test_discovery_manager_hybrid_vs_search():
    from unittest.mock import AsyncMock, patch
    from app.services.competitors.manager import DiscoveryManager
    from app.services.competitors.enums import DiscoveryProvider
    from app.services.competitors.models import CompetitorDiscoveryRequest
    from app.services.competitors.providers.models import (
        SearchResponse,
        SearchCandidate,
    )

    manager = DiscoveryManager()

    # Mock search provider returned by factory
    mock_provider = AsyncMock()
    mock_provider.provider_name = "tavily"
    mock_provider.search.return_value = SearchResponse(
        query="test query",
        provider="tavily",
        duration_seconds=0.5,
        candidates=[
            SearchCandidate(
                title="Direct Broker",
                url="https://broker.com",
                snippet="Broker",
                rank=1,
            )
        ],
        success=True,
    )

    # Mock validator
    mock_validator = AsyncMock()
    mock_validator.validate.return_value = []
    manager.validator = mock_validator

    with patch(
        "app.services.competitors.manager.DiscoveryProviderFactory.create",
        return_value=mock_provider,
    ):
        # 1. Test SEARCH provider (should bypass validator.validate)
        req_search = CompetitorDiscoveryRequest(
            target_url="https://target.com",
            max_results=5,
            provider=DiscoveryProvider.SEARCH,
        )
        res_search = await manager.discover(req_search)
        assert len(res_search.competitors) == 1
        assert res_search.competitors[0].name == "Direct Broker"
        assert not mock_validator.validate.called

        # 2. Test HYBRID provider (should run validator.validate)
        mock_validator.validate.reset_mock()
        req_hybrid = CompetitorDiscoveryRequest(
            target_url="https://target.com",
            max_results=5,
            provider=DiscoveryProvider.HYBRID,
        )
        await manager.discover(req_hybrid)
        assert mock_validator.validate.called

@pytest.mark.asyncio
async def test_discovery_manager_filters_target_self_match():
    from unittest.mock import AsyncMock, patch
    from app.services.competitors import DiscoveryManager
    from app.services.competitors.models import CompetitorDiscoveryRequest
    from app.services.competitors.enums import DiscoveryProvider
    from app.services.competitors.providers.models import SearchResponse, SearchCandidate

    manager = DiscoveryManager()
    
    mock_provider = AsyncMock()
    mock_provider.provider_name = "mock"
    mock_provider.search.return_value = SearchResponse(
        query="test",
        provider="mock",
        duration_seconds=0.1,
        candidates=[
            SearchCandidate(
                title="Target Self Match",
                url="https://www.target.com/path",
                snippet="Snippet",
                rank=1,
            ),
            SearchCandidate(
                title="Real Competitor",
                url="https://competitor.com",
                snippet="Snippet",
                rank=2,
            )
        ],
        success=True,
    )

    with patch(
        "app.services.competitors.manager.DiscoveryProviderFactory.create",
        return_value=mock_provider,
    ):
        req = CompetitorDiscoveryRequest(
            target_url="https://target.com",
            max_results=5,
            provider=DiscoveryProvider.SEARCH,
        )
        result = await manager.discover(req)
        
        assert len(result.competitors) == 1
        assert result.competitors[0].name == "Real Competitor"
        assert str(result.competitors[0].domain) == "https://competitor.com/"
