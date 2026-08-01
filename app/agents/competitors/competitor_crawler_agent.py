from __future__ import annotations

import asyncio
from loguru import logger
from app.agents.base.agent import BaseAgent, AgentMetadata, WorkflowContext
from app.schemas.crawler import CrawlerInput
from app.services.crawler import crawler_manager


class CompetitorCrawlerAgent(BaseAgent):
    """Orchestrated agent that crawls discovered competitor sites concurrently."""

    metadata: ClassVar[AgentMetadata] = AgentMetadata(
        name="competitor_crawler",
        depends_on=("competitor_discovery",),
        timeout_seconds=90.0,
    )

    async def run(self, input_data: any, context: WorkflowContext) -> dict[str, dict]:
        # 1. Get competitor discovery output from prior stage
        discovery_output = context.get_output("competitor_discovery")
        competitors_list = discovery_output.get("competitors", []) if isinstance(discovery_output, dict) else getattr(discovery_output, "competitors", [])

        if not competitors_list:
            logger.warning("No competitors found by discovery agent - skipping crawl.")
            return {}

        results = {}

        # 2. Run crawl tasks concurrently
        async def crawl_one(comp):
            domain_str = str(comp.domain if hasattr(comp, "domain") else comp.get("domain", ""))
            if not domain_str:
                return
            try:
                logger.info(f"Crawling competitor: {domain_str}")
                # Keep competitor crawls minimal/lightweight
                crawler_input = CrawlerInput(
                    url=domain_str,
                    max_pages=3,
                    follow_links=True,
                    use_cache=True,
                )
                crawl_result = await crawler_manager.crawl(crawler_input)
                results[domain_str] = crawl_result.model_dump()
            except Exception as e:
                logger.error(f"Failed to crawl competitor {domain_str}: {e}")
                results[domain_str] = {"pages": [], "errors": [str(e)]}

        await asyncio.gather(*(crawl_one(comp) for comp in competitors_list))
        return results
