import pytest
import httpx
from httpx import AsyncClient
from unittest.mock import patch
from datetime import datetime, timezone

from app.main import app
from app.services.crawler.models import CrawlResult, CrawledPage, CrawlStatistics
from app.services.crawler.enums import CrawlStatus, CrawlProvider


@pytest.mark.asyncio
async def test_analyze_endpoint():
    mock_target_page = CrawledPage(
        url="https://target.com",
        title="Target SaaS Login",
        description="Target description",
        markdown="Target body with react-dom",
        html="""
        <html>
            <head><title>Target SaaS Login</title></head>
            <body><h1>Target</h1><nav><a href="/login">Login</a></nav></body>
        </html>
        """
    )
    
    mock_competitor_page = CrawledPage(
        url="https://competitor.com",
        title="Competitor Portal",
        description="Competitor description",
        markdown="Competitor body with react-dom",
        html="""
        <html>
            <head><title>Competitor Portal</title></head>
            <body><h1>Competitor</h1><nav><a href="/login">Login</a></nav></body>
        </html>
        """
    )

    mock_target_crawl = CrawlResult(
        status=CrawlStatus.SUCCESS,
        provider=CrawlProvider.FIRECRAWL,
        root_url="https://target.com",
        pages=[mock_target_page],
        statistics=CrawlStatistics(),
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc)
    )

    mock_competitor_crawl = CrawlResult(
        status=CrawlStatus.SUCCESS,
        provider=CrawlProvider.FIRECRAWL,
        root_url="https://competitor.com",
        pages=[mock_competitor_page],
        statistics=CrawlStatistics(),
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc)
    )

    with patch("app.services.intelligence.orchestrator.crawler_manager.crawl") as mock_crawl:
        mock_crawl.side_effect = [mock_target_crawl, mock_competitor_crawl]

        transport = httpx.ASGITransport(app=app)
        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/analyze",
                json={
                    "url": "https://target.com",
                    "competitors": ["https://competitor.com"]
                },
            )
            assert response.status_code == 200
            
            data = response.json()
            assert data["status"] == "completed"
            assert data["job_id"] == "sync-analysis"


@pytest.mark.asyncio
async def test_health_endpoint():
    transport = httpx.ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "website-intelligence"


@pytest.mark.asyncio
async def test_version_endpoint():
    transport = httpx.ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.get("/api/v1/version")
        assert response.status_code == 200
        data = response.json()
        assert data["version"] == "1.0.0"
        assert data["api"] == "v1"
