import httpx
import pytest
from httpx import AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_discover_endpoint():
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
