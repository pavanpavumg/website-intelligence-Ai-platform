"""
Web Crawler Agent

Responsibilities:
- Accept validated crawler input
- Execute the crawl workflow
- Persist crawl results
- Return typed output

This agent intentionally contains no crawling logic.
"""

from app.core.agent import BaseAgent
from app.core.context import AgentContext
from app.schemas.crawler import CrawlerInput
from app.models.reports.website_report import WebsiteReport
from app.services.crawler import crawler_manager
from app.services.storage import storage_manager


class WebCrawlerAgent(
    BaseAgent[CrawlerInput, WebsiteReport]
):
    """Production Web Crawler Agent."""

    name = "web_crawler"

    description = "Crawls websites using configured providers."

    async def execute(
        self,
        context: AgentContext,
        input_data: CrawlerInput,
    ) -> WebsiteReport:

        self.logger.info(
            f"Starting crawl: {input_data.url}"
        )

        crawl_result = await crawler_manager.crawl(
            input_data
        )

        await storage_manager.save_crawl(
            crawl_result
        )

        self.logger.success(
            f"Crawl completed ({len(crawl_result.pages)} pages)"
        )

        return WebsiteReport(
            url=str(input_data.url),
            crawl=crawl_result.model_dump()
        )
