from __future__ import annotations

from loguru import logger
from app.agents.base.agent import BaseAgent, AgentMetadata, WorkflowContext
from app.services.intelligence.extractor import ContentExtractor
from app.services.intelligence.technology_detector import TechnologyDetector


class PerformanceAgent(BaseAgent):
    """Orchestrated agent that performs technology stack detection on a crawled website."""

    metadata: ClassVar[AgentMetadata] = AgentMetadata(
        name="performance_audit",
        depends_on=("seo_audit",),
        timeout_seconds=30.0,
    )

    async def run(self, input_data: any, context: WorkflowContext) -> list[dict]:
        # 1. Retrieve the crawler output from prior stage
        crawler_output = context.get_output("web_crawler")
        crawl_dict = crawler_output.get("crawl") if isinstance(crawler_output, dict) else getattr(crawler_output, "crawl", {})
        
        pages = crawl_dict.get("pages", [])
        if not pages:
            logger.warning("No pages found in crawler output - skipping technology detection.")
            return []

        # Use the homepage (first page) for analysis
        homepage = pages[0]
        root_url = crawl_dict.get("root_url") or getattr(crawler_output, "url", "")

        # 2. Extract snapshot
        extractor = ContentExtractor()
        c_dict = {
            "html": homepage.get("html") or "",
            "markdown": homepage.get("markdown") or "",
            "metadata": {
                "sourceURL": str(homepage.get("url") or root_url)
            }
        }
        snapshot = await extractor.extract(c_dict)

        # 3. Detect Technologies
        detector = TechnologyDetector()
        snapshot = await detector.detect(snapshot)

        return [tech.model_dump() for tech in snapshot.technologies]
