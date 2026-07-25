import pytest
from unittest.mock import patch
from app.providers.firecrawl_provider import FirecrawlProvider, CrawlProviderError
from app.config import settings
from pydantic import SecretStr


def test_validation_raises_on_empty_api_key():
    with patch.object(settings, "FIRECRAWL_API_KEY", SecretStr("")):
        with pytest.raises(ValueError, match="FIRECRAWL_API_KEY is not configured."):
            FirecrawlProvider()


@pytest.mark.asyncio
async def test_crawl_normalizes_response():
    with patch.object(settings, "FIRECRAWL_API_KEY", SecretStr("test-key")):
        provider = FirecrawlProvider()
        
        mock_result = {
            "markdown": "# Mock page",
            "html": "<html></html>",
            "metadata": {"title": "Mock Title"}
        }
        
        with patch.object(provider.client, "scrape_url", return_value=mock_result) as mock_scrape:
            res = await provider.crawl("https://example.com")
            
            assert res["url"] == "https://example.com"
            assert res["markdown"] == "# Mock page"
            assert res["html"] == "<html></html>"
            assert res["metadata"] == {"title": "Mock Title"}
            mock_scrape.assert_called_once_with("https://example.com", formats=["markdown", "html"])


@pytest.mark.asyncio
async def test_crawl_retries_and_raises():
    with patch.object(settings, "FIRECRAWL_API_KEY", SecretStr("test-key")):
        provider = FirecrawlProvider()
        
        with patch.object(provider.client, "scrape_url", side_effect=Exception("API Error")) as mock_scrape:
            with patch("asyncio.sleep", return_value=None) as mock_sleep:
                with pytest.raises(CrawlProviderError, match="Failed to crawl https://example.com after 3 attempts"):
                    await provider.crawl("https://example.com")
                
                assert mock_scrape.call_count == 3
                assert mock_sleep.call_count == 2
