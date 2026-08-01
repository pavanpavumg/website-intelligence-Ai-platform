from __future__ import annotations

from typing import ClassVar
from app.agents.base.agent import BaseAgent, AgentMetadata, WorkflowContext
from app.schemas.crawler import CrawlerInput
from app.services.crawler import crawler_manager


class OrchestratedWebCrawlerAgent(BaseAgent):
    """Orchestrated agent that crawls the target website."""

    metadata: ClassVar[AgentMetadata] = AgentMetadata(
        name="web_crawler",
        timeout_seconds=60.0,
    )

    async def run(self, input_data: any, context: WorkflowContext) -> dict:
        url = input_data.get("url") if isinstance(input_data, dict) else getattr(input_data, "url", None)
        if not url:
            raise ValueError("No target URL provided to crawler agent")

        max_pages = input_data.get("max_pages", 5) if isinstance(input_data, dict) else 5

        crawler_input = CrawlerInput(
            url=str(url),
            max_pages=max_pages,
        )
        
        crawl_result = await crawler_manager.crawl(crawler_input)
        return {
            "url": str(url),
            "crawl": crawl_result.model_dump()
        }
