import pytest
from datetime import datetime, timezone
from unittest.mock import patch

from app.services.intelligence import (
    IntelligencePipeline,
    IntelligenceManager,
    TargetExtractionStep,
    CompetitorExtractionStep,
    FeatureExtractionStep,
    TechnologyDetectionStep,
    SEOAnalysisStep,
    ComparisonStep,
    ReportGenerationStep,
)
from app.services.crawler.models import CrawlResult, CrawledPage, CrawlStatistics
from app.services.crawler.enums import CrawlStatus, CrawlProvider


@pytest.mark.asyncio
async def test_intelligence_pipeline():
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

        pipeline = IntelligencePipeline([
            TargetExtractionStep(),
            CompetitorExtractionStep(),
            FeatureExtractionStep(),
            TechnologyDetectionStep(),
            SEOAnalysisStep(),
            ComparisonStep(),
            ReportGenerationStep(),
        ])

        manager = IntelligenceManager(pipeline)

        report = await manager.analyze(
            target_url="https://target.com",
            competitors=["https://competitor.com"]
        )

        assert report is not None
        assert report.summary is not None
        assert len(report.competitors) == 1
        assert report.competitors[0].competitor == "competitor.com"
