from unittest.mock import AsyncMock

import pytest

from app.providers.crawl_provider import CrawlProvider
from app.services.crawl_manager import CrawlManager


class MockCrawlProvider(CrawlProvider):

    async def crawl(self, url: str) -> dict:
        return {
            "html": "<html><body>Mock</body></html>",
            "markdown": "Mock",
            "metadata": {"url": url}
        }

    async def health_check(self) -> bool:
        return True


@pytest.mark.asyncio
async def test_crawl_manager_caching_and_validation():
    provider = MockCrawlProvider()
    manager = CrawlManager(provider)

    # 1. Successful crawl
    result = await manager.crawl("https://example.com")
    assert result["html"] == "<html><body>Mock</body></html>"

    # 2. Cache check
    provider.crawl = AsyncMock(return_value={"html": "<html><body>New Mock</body></html>"})
    cached_result = await manager.crawl("https://example.com")
    assert cached_result["html"] == "<html><body>Mock</body></html>"
    provider.crawl.assert_not_called()

    # 3. Invalid URL validation
    with pytest.raises(ValueError, match="Invalid URL scheme."):
        await manager.crawl("ftp://invalid-scheme.com")
