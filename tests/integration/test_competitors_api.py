import httpx
import pytest
import respx
from httpx import AsyncClient, Response

from app.main import app


@pytest.mark.asyncio
@respx.mock
async def test_discover_endpoint():
    from unittest.mock import AsyncMock, patch

    # Mock BusinessClassifier to avoid outgoing HTTP/LLM calls
    with patch("app.services.competitors.providers.tavily_search_provider.BusinessClassifier") as mock_cls:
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

        transport = httpx.ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/competitors/discover",
                json={
                    "url": "https://deepmind.google/",
                    "max_results": 5,
                },
            )
            assert response.status_code == 200
            
            data = response.json()
            assert "company" in data
            assert len(data["competitors"]) == 2
            assert any(c["name"] == "Anthropic" for c in data["competitors"])
