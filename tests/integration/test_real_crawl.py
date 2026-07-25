import pytest
from pydantic import HttpUrl, TypeAdapter

from app.agents.crawler.web_crawler_agent import WebCrawlerAgent
from app.core.context import AgentContext
from app.schemas.crawler import CrawlerInput


@pytest.mark.asyncio
async def test_agent_uses_real_firecrawl_api():
    # Instantiate the real agent without mocks
    agent = WebCrawlerAgent()
    
    # Configure input parameters for the live URL
    input_data = CrawlerInput(
        url=TypeAdapter(HttpUrl).validate_python("https://example.com"),
        provider="firecrawl",
        strategy="full_site",
        max_pages=1,
        use_cache=False  # Bypass cache to guarantee a live request
    )
    
    context = AgentContext()
    
    # Run the crawl (hits the real Firecrawl API using the configured key)
    result = await agent.execute(context, input_data)
    
    # Verify structure and data
    assert str(result.url) == "https://example.com/"
    assert result.crawl["status"] == "success"
    assert len(result.crawl["pages"]) > 0
    assert str(result.crawl["pages"][0]["url"]) in ("https://example.com/", "https://example.com")
    assert "Example Domain" in result.crawl["pages"][0]["markdown"]
