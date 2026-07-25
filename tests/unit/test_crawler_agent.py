from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest
from pydantic import HttpUrl, TypeAdapter

from app.agents.crawler.web_crawler_agent import WebCrawlerAgent
from app.services.crawler.enums import CrawlProvider, CrawlStatus
from app.services.crawler.models import CrawlResult, CrawlStatistics


@pytest.mark.asyncio
async def test_agent_calls_manager(mocker):
    manager = AsyncMock()
    
    # Construct a valid CrawlResult structure bypassing validators using model_construct()
    mock_result = CrawlResult.model_construct(
        status=CrawlStatus.SUCCESS,
        provider=CrawlProvider.FIRECRAWL,
        root_url=TypeAdapter(HttpUrl).validate_python("https://example.com"),
        pages=[],
        statistics=CrawlStatistics.model_construct(total_pages=0, successful_pages=0, failed_pages=0, crawl_duration=0.1),
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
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

    input_data = mocker.Mock()
    input_data.url = "https://example.com"

    result = await agent.execute(
        context=mocker.Mock(),
        input_data=input_data,
    )

    assert result.url == "https://example.com"
    assert result.crawl is not None
    manager.crawl.assert_called_once()
    storage.save_crawl.assert_called_once()
