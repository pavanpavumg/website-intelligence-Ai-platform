import pytest
from unittest.mock import AsyncMock
from datetime import datetime, timezone

from app.agents.crawler.web_crawler_agent import WebCrawlerAgent
from app.services.crawler.models import CrawlResult, CrawlStatistics
from app.services.crawler.enums import CrawlStatus, CrawlProvider


@pytest.mark.asyncio
async def test_agent_calls_manager(mocker):
    manager = AsyncMock()
    
    # Construct a valid CrawlResult structure bypassing validators using model_construct()
    mock_result = CrawlResult.model_construct(
        status=CrawlStatus.SUCCESS,
        provider=CrawlProvider.FIRECRAWL,
        root_url="https://example.com",
        pages=[],
        statistics=CrawlStatistics.model_construct(total_pages=0, successful_pages=0, failed_pages=0, crawl_duration=0.1),
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        errors=[]
    )
    manager.crawl.return_value = mock_result

    mocker.patch(
        "app.agents.crawler.web_crawler_agent.crawler_manager",
        manager,
    )

    storage = AsyncMock()
    mocker.patch(
        "app.agents.crawler.web_crawler_agent.storage_manager",
        storage,
    )

    agent = WebCrawlerAgent()

    await agent.execute(
        context=mocker.Mock(),
        input_data=mocker.Mock(),
    )

    manager.crawl.assert_called_once()
    storage.save_crawl.assert_called_once()
