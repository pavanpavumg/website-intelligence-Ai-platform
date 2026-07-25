import httpx
import pytest
from httpx import AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_crawl_endpoint():
    transport = httpx.ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/crawler/crawl",
            json={
                "url": "https://example.com",
                "provider": "firecrawl",
                "strategy": "full_site",
                "max_pages": 1,
            },
        )
        assert response.status_code == 200
