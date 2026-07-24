import pytest
from unittest.mock import AsyncMock
from datetime import datetime, timezone

from app.services.crawler.firecrawl import FirecrawlProvider
from app.services.crawler.models import CrawlRequest
from app.services.crawler.enums import CrawlProvider, CrawlStrategy


@pytest.mark.asyncio
async def test_firecrawl_provider_success(mocker):
    provider = FirecrawlProvider()

    fake_response = {
        "success": True,
        "data": {
            "url": "https://example.com/",
            "markdown": "# Home",
            "html": "<html></html>",
            "metadata": {
                "title": "Example"
            },
        },
    }

    mocker.patch.object(
        provider,
        "_execute",
        AsyncMock(return_value=fake_response),
    )

    request = CrawlRequest(
        url="https://example.com/",
        provider=CrawlProvider.FIRECRAWL,
        strategy=CrawlStrategy.FULL_SITE,
        max_pages=1,
    )

    result = await provider.crawl(request)

    assert result.status.value == "success"
    assert len(result.pages) == 1
    assert str(result.pages[0].url) == "https://example.com/"
