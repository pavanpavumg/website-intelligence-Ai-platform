import pytest
from unittest.mock import AsyncMock

from app.services.crawler.manager import CrawlerManager
from app.services.crawler.models import CrawlRequest
from app.services.crawler.enums import CrawlStatus, CrawlProvider, CrawlStrategy


@pytest.mark.asyncio
async def test_manager_calls_provider(mocker):
    manager = CrawlerManager()

    provider = AsyncMock()
    mock_result = mocker.Mock()
    mock_result.status = CrawlStatus.FAILED
    mock_result.pages = []
    provider.crawl.return_value = mock_result

    mocker.patch(
        "app.services.crawler.factory.CrawlerFactory.create",
        return_value=provider,
    )

    request = CrawlRequest(
        url="https://example.com/",
        provider=CrawlProvider.FIRECRAWL,
        strategy=CrawlStrategy.FULL_SITE,
        max_pages=1,
        use_cache=False
    )

    result = await manager.crawl(request)

    provider.crawl.assert_called_once_with(request)
    assert result == mock_result
