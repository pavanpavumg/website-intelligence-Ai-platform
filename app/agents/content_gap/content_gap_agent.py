from __future__ import annotations

from loguru import logger
from app.agents.base.agent import BaseAgent, AgentMetadata, WorkflowContext
from app.services.intelligence.extractor import ContentExtractor
from app.services.intelligence.keywords import FEATURE_KEYWORDS


class ContentGapAgent(BaseAgent):
    """Orchestrated agent that finds keyword and copy length gaps between target and competitor sites."""

    metadata: ClassVar[AgentMetadata] = AgentMetadata(
        name="content_gap",
        depends_on=("competitor_analysis",),
        timeout_seconds=30.0,
    )

    async def run(self, input_data: any, context: WorkflowContext) -> dict:
        # 1. Retrieve competitor analysis results
        analysis_results = context.get_output("competitor_analysis")
        if not analysis_results:
            logger.warning("No competitor analysis output found - skipping content gap analysis.")
            return {"word_count_gap": {}, "keyword_gap": {}}

        # 2. Retrieve target crawled content
        crawler_output = context.get_output("web_crawler")
        crawl_dict = crawler_output.get("crawl") if isinstance(crawler_output, dict) else getattr(crawler_output, "crawl", {})
        pages = crawl_dict.get("pages", [])
        if not pages:
            return {"word_count_gap": {}, "keyword_gap": {}}

        homepage = pages[0]
        extractor = ContentExtractor()
        target_snapshot = await extractor.extract({
            "html": homepage.get("html") or "",
            "markdown": homepage.get("markdown") or "",
            "metadata": {"sourceURL": str(homepage.get("url") or "")}
        })

        target_text = (target_snapshot.raw_content or "").lower()
        target_words = len(target_text.split())

        # Identify keywords present on target
        target_keywords = set()
        for category, keywords in FEATURE_KEYWORDS.items():
            if any(kw.lower() in target_text for kw in keywords):
                target_keywords.add(category)

        # 3. Analyze competitors
        competitor_crawls = context.get_output("competitor_crawler") or {}
        word_count_gaps = {}
        keyword_gaps = {}

        for comp_domain, comp_crawl in competitor_crawls.items():
            comp_pages = comp_crawl.get("pages", [])
            if not comp_pages:
                continue
            
            comp_homepage = comp_pages[0]
            comp_url = comp_domain if comp_domain.startswith("http") else f"http://{comp_domain}"
            comp_snapshot = await extractor.extract({
                "html": comp_homepage.get("html") or "",
                "markdown": comp_homepage.get("markdown") or "",
                "metadata": {"sourceURL": comp_url}
            })
            
            comp_text = (comp_snapshot.raw_content or "").lower()
            comp_words = len(comp_text.split())
            
            # Identify keywords present on competitor
            comp_keywords = set()
            for category, keywords in FEATURE_KEYWORDS.items():
                if any(kw.lower() in comp_text for kw in keywords):
                    comp_keywords.add(category)

            # Record word count gap
            word_count_gaps[comp_domain] = {
                "target_words": target_words,
                "competitor_words": comp_words,
                "difference": comp_words - target_words
            }

            # Record keyword gap
            missing_keywords = sorted(list(comp_keywords - target_keywords))
            keyword_gaps[comp_domain] = {
                "competitor_keywords": sorted(list(comp_keywords)),
                "missing_keywords_in_target": missing_keywords
            }

        return {
            "word_count_gap": word_count_gaps,
            "keyword_gap": keyword_gaps
        }
