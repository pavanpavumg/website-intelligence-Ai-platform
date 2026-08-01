from __future__ import annotations

from typing import ClassVar
from loguru import logger
from app.agents.base.agent import BaseAgent, AgentMetadata, WorkflowContext
from app.services.intelligence.extractor import ContentExtractor
from app.services.intelligence.seo import SEOAnalyzer


class SeoAgent(BaseAgent):
    """Orchestrated agent that performs SEO technical audits on a crawled website."""

    metadata: ClassVar[AgentMetadata] = AgentMetadata(
        name="seo_audit",
        depends_on=("web_crawler",),
        timeout_seconds=30.0,
    )

    async def run(self, input_data: any, context: WorkflowContext) -> dict:
        # 1. Retrieve the crawler output from prior stage
        crawler_output = context.get_output("web_crawler")
        crawl_dict = crawler_output.get("crawl") if isinstance(crawler_output, dict) else getattr(crawler_output, "crawl", {})
        
        pages = crawl_dict.get("pages", [])
        if not pages:
            logger.warning("No pages found in crawler output - skipping SEO analysis.")
            return {"score": 0, "issues": [], "recommendations": []}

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

        # 3. Analyze SEO
        analyzer = SEOAnalyzer()
        audit = await analyzer.analyze(snapshot)

        return audit.model_dump()
