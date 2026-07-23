import asyncio
import concurrent.futures
from app.agents.base import BaseAgent
from app.services.crawler.models import CrawlRequest, CrawlResult
from app.services.crawler import crawler_manager


class WebCrawlerAgent(BaseAgent[CrawlRequest, CrawlResult]):
    """
    Agent responsible for discovering, scraping, and parsing page contents from websites.
    """
    
    name = "WebCrawlerAgent"
    description = "Discovers and crawls web pages converting them to structured markdown."

    def execute(self, data: CrawlRequest) -> CrawlResult:
        # Resolve the async execution of the crawler manager synchronously.
        # This bridges BaseAgent's sync run cycle with the crawler's async Playwright/HTTPX engines.
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
            
        if loop and loop.is_running():
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(lambda: asyncio.run(crawler_manager.crawl(data)))
                return future.result()
        else:
            return asyncio.run(crawler_manager.crawl(data))
