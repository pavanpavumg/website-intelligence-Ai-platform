from unittest.mock import AsyncMock

import pytest

from app.services.crawler.enums import CrawlProvider, CrawlStatus, CrawlStrategy
from app.services.crawler.manager import CrawlerManager
from app.services.crawler.models import CrawlRequest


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

@pytest.mark.asyncio
async def test_manager_cache_contamination_validation(mocker):
    from app.services.crawler.manager import CrawlProviderError
    from app.services.crawler.models import CrawledPage
    
    manager = CrawlerManager()
    provider = AsyncMock()
    
    mock_result_mismatch = mocker.Mock()
    mock_result_mismatch.status = CrawlStatus.SUCCESS
    mock_result_mismatch.pages = [
        CrawledPage(
            url="https://different.com/page",
            html="<html></html>",
            markdown="",
            status_code=200,
            title="Different Domain"
        )
    ]
    provider.crawl.return_value = mock_result_mismatch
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
    
    with pytest.raises(CrawlProviderError) as exc_info:
        await manager.crawl(request)
    assert "resolved to inconsistent domain" in str(exc_info.value)
    
    mock_result_checkout = mocker.Mock()
    mock_result_checkout.status = CrawlStatus.SUCCESS
    mock_result_checkout.pages = [
        CrawledPage(
            url="https://example.com/checkout",
            html="<html></html>",
            markdown="",
            status_code=200,
            title="Razorpay Checkout"
        )
    ]
    provider.crawl.return_value = mock_result_checkout
    
    with pytest.raises(CrawlProviderError) as exc_info:
        await manager.crawl(request)
    assert "third-party payment checkout widget" in str(exc_info.value)
