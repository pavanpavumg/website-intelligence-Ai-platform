from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch

from app.orchestration.orchestrator import AgentOrchestrator
from app.orchestration.production_registry import get_production_registry
from app.services.crawler.models import CrawlResult, CrawledPage, CrawlStatistics
from app.services.crawler.enums import CrawlProvider, CrawlStatus
from app.services.competitors.models import (
    CompetitorDiscoveryResult,
    Competitor,
    CompetitorDiscoveryStatistics,
)
from app.services.competitors.enums import DiscoveryProvider, DiscoveryStatus, CompetitorType
from datetime import datetime


@pytest.mark.asyncio
async def test_full_orchestrated_pipeline_execution():
    # 1. Setup mocked crawler result
    mock_crawl_result = CrawlResult(
        status=CrawlStatus.SUCCESS,
        provider=CrawlProvider.FIRECRAWL,
        root_url="https://groww.in/",
        pages=[
            CrawledPage(
                url="https://groww.in/",
                title="Groww - Direct Mutual Funds, Stock Broking",
                description="Invest in direct mutual funds, stocks, ETF, wealth management in India.",
                html="<html><head><title>Groww</title></head><body><h1>Groww Investment</h1><h2>Direct Funds</h2><p>Invest online.</p></body></html>",
                markdown="Groww Investment. Direct Funds. Invest online.",
                status_code=200,
            )
        ],
        statistics=CrawlStatistics(total_pages=1, successful_pages=1, failed_pages=0, crawl_duration=0.5),
        started_at=datetime.now(),
        completed_at=datetime.now(),
    )

    # 2. Setup mocked discovery result
    mock_discovery_result = CompetitorDiscoveryResult(
        status=DiscoveryStatus.SUCCESS,
        target_url="https://groww.in/",
        provider=DiscoveryProvider.HYBRID,
        competitors=[
            Competitor(
                name="Zerodha",
                domain="https://zerodha.com/",
                competitor_type=CompetitorType.DIRECT,
                confidence=1.0,
                description="Discount stock broker offering online trading in stocks and mutual funds.",
            )
        ],
        statistics=CompetitorDiscoveryStatistics(candidates_found=1, validated=1, rejected=0, duration_seconds=1.2),
        started_at=datetime.now(),
        completed_at=datetime.now(),
    )

    # 3. Setup mocked competitor crawl result
    mock_comp_crawl_result = CrawlResult(
        status=CrawlStatus.SUCCESS,
        provider=CrawlProvider.FIRECRAWL,
        root_url="https://zerodha.com/",
        pages=[
            CrawledPage(
                url="https://zerodha.com/",
                title="Zerodha - Online stock trading",
                description="India's largest discount broker offering API trading and direct mutual funds.",
                html="<html><head><title>Zerodha</title></head><body><h1>Zerodha Broking</h1><h2>Discount Brokerage</h2><p>Online stock trading and developer API.</p></body></html>",
                markdown="Zerodha Broking. Discount Brokerage. Developer API reference documentation.",
                status_code=200,
            )
        ],
        statistics=CrawlStatistics(total_pages=1, successful_pages=1, failed_pages=0, crawl_duration=0.5),
        started_at=datetime.now(),
        completed_at=datetime.now(),
    )

    # 4. Instantiate production registry and orchestrator
    registry = get_production_registry()
    orchestrator = AgentOrchestrator(registry)

    # 5. Patch external crawler manager and discovery manager
    with patch("app.services.crawler.crawler_manager.crawl", new_callable=AsyncMock) as mock_crawl, \
         patch("app.services.competitors.manager.DiscoveryManager.discover", new_callable=AsyncMock) as mock_discover:
        
        # Define side effects: return target crawl first, then competitor crawl
        mock_crawl.side_effect = [mock_crawl_result, mock_comp_crawl_result]
        mock_discover.return_value = mock_discovery_result

        # Run the full pipeline targeting 'report_generator' which transitively triggers all dependencies
        result = await orchestrator.execute(
            requested_agents=["report_generator"],
            request={"url": "https://groww.in/", "max_pages": 1, "max_results": 1},
        )

        # 6. Asserts
        assert result.all_succeeded, f"Pipeline execution failed. Errors: {result.failed}"
        assert "web_crawler" in result.results
        assert "competitor_discovery" in result.results
        assert "competitor_crawler" in result.results
        assert "seo_audit" in result.results
        assert "performance_audit" in result.results
        assert "competitor_analysis" in result.results
        assert "content_gap" in result.results
        assert "recommendations" in result.results
        assert "report_generator" in result.results

        # Verify output structure of the report generator
        report_output = result.results["report_generator"].output
        assert "summary" in report_output
        assert len(report_output["strengths"]) > 0
        assert len(report_output["recommendations"]) > 0
        assert len(report_output["competitors"]) > 0
