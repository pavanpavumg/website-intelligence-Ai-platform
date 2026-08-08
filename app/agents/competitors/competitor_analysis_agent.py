from __future__ import annotations

import asyncio
from typing import ClassVar
from loguru import logger
from app.agents.base.agent import BaseAgent, AgentMetadata, WorkflowContext
from app.services.intelligence.extractor import ContentExtractor
from app.services.intelligence.feature_extractor import FeatureExtractor
from app.services.intelligence.technology_detector import TechnologyDetector
from app.services.intelligence.seo import SEOAnalyzer
from app.services.intelligence.seo_models import SEOAudit
from app.services.intelligence.comparison import ComparisonEngine


class CompetitorAnalysisAgent(BaseAgent):
    """Orchestrated agent that analyzes crawled competitor websites and compares them to the target."""

    metadata: ClassVar[AgentMetadata] = AgentMetadata(
        name="competitor_analysis",
        depends_on=("competitor_crawler", "performance_audit"),
        timeout_seconds=90.0,
    )

    async def run(self, input_data: any, context: WorkflowContext) -> dict[str, dict]:
        # 1. Re-build target website snapshot, features, and technologies
        crawler_output = context.get_output("web_crawler")
        crawl_dict = crawler_output.get("crawl") if isinstance(crawler_output, dict) else getattr(crawler_output, "crawl", {})
        
        pages = crawl_dict.get("pages", [])
        if not pages:
            logger.warning("No target pages found - skipping competitor analysis.")
            return {}

        homepage = pages[0]
        root_url = crawl_dict.get("root_url") or getattr(crawler_output, "url", "")

        extractor = ContentExtractor()
        c_dict = {
            "html": homepage.get("html") or "",
            "markdown": homepage.get("markdown") or "",
            "metadata": {
                "sourceURL": str(homepage.get("url") or root_url)
            }
        }
        target_snapshot = await extractor.extract(c_dict)

        # Populate target features & technologies
        feature_extractor = FeatureExtractor()
        tech_detector = TechnologyDetector()
        target_snapshot = await feature_extractor.extract(target_snapshot)
        target_snapshot = await tech_detector.detect(target_snapshot)

        # Retrieve target SEO audit
        target_seo_dict = context.get_output("seo_audit")
        target_seo_audit = SEOAudit(**target_seo_dict)

        # 2. Get crawled competitors list
        competitor_crawls = context.get_output("competitor_crawler")
        if not competitor_crawls:
            logger.warning("No crawled competitors found - skipping competitor analysis.")
            return {}

        comparison_results = {}
        comparison_engine = ComparisonEngine()
        seo_analyzer = SEOAnalyzer()

        async def process_competitor(comp_domain, comp_crawl):
            comp_pages = comp_crawl.get("pages", [])
            if not comp_pages:
                return None

            comp_homepage = comp_pages[0]
            comp_url = comp_crawl.get("root_url") or comp_homepage.get("url") or f"http://{comp_domain}"
            
            comp_c_dict = {
                "html": comp_homepage.get("html") or "",
                "markdown": comp_homepage.get("markdown") or "",
                "metadata": {
                    "sourceURL": str(comp_url)
                }
            }

            try:
                # Extract competitor snapshot
                comp_snapshot = await extractor.extract(comp_c_dict)
                comp_snapshot = await feature_extractor.extract(comp_snapshot)
                comp_snapshot = await tech_detector.detect(comp_snapshot)

                # Compute competitor SEO audit
                comp_seo_audit = await seo_analyzer.analyze(comp_snapshot)

                # Execute comparison
                comparison = await comparison_engine.compare(
                    target=target_snapshot,
                    competitor=comp_snapshot,
                    target_audit=target_seo_audit,
                    competitor_audit=comp_seo_audit,
                )

                # Extract LLM grounded fields
                try:
                    from app.ai.providers.factory import AIProviderFactory
                    import json
                    provider = AIProviderFactory.create()
                    
                    comp_name = comp_homepage.get("title") or comp_domain.split(".")[0].title()
                    crawled_text = comp_snapshot.raw_content or ""
                    
                    # Prompt forcing citation, no guessing, and structured json output
                    prompt = f"""You are analyzing a competitor's website for a competitive intelligence
report. Use ONLY the content provided below — do not use outside
knowledge about this company, and do not infer facts that aren't
supported by the text.

COMPETITOR: {comp_name} ({comp_domain})
CRAWLED CONTENT:
{crawled_text}

Extract the following as JSON. For each field, if the content doesn't
clearly support an answer, use null rather than guessing — a missing
field is more useful than a wrong one in this report.

{{
  "products_services": ["short phrase per product/service actually named in the content"],
  "pricing_model": "one of: free | freemium | subscription | usage-based | quote-only | not_disclosed",
  "pricing_evidence": "the exact phrase/sentence that supports pricing_model, or null",
  "target_audience": "who the content addresses (e.g. 'enterprise IT teams', 'individual retail investors') or null",
  "value_proposition": "the core claim the company makes about itself, in their own words where possible",
  "content_topics": ["3-5 topics actually covered in blog/content sections, if present"],
  "notable_strength": "one specific, concrete strength with a quote or citation from the content — not a generic claim",
  "notable_weakness": "one specific gap or limitation visible in the content itself (e.g. no pricing page, no case studies) — only from what's absent/visible, not speculation"
}}

Respond with ONLY the JSON object, no other text."""

                    llm_data = {}
                    for attempt in range(2):
                        try:
                            response = await provider.generate(prompt, temperature=0.0)
                            text = response.text.strip()
                            if text.startswith("```"):
                                text = text.split("```")[1]
                                if text.startswith("json"):
                                    text = text[4:]
                            text = text.strip().strip("`").strip()
                            llm_data = json.loads(text)
                            break
                        except Exception as parse_exc:
                            logger.warning(f"Failed parsing competitor analysis JSON on attempt {attempt + 1} for {comp_domain}: {parse_exc}")

                    # Log pricing evidence and citation fields for manual spot-checking
                    logger.info(f"[{comp_domain}] pricing_model: {llm_data.get('pricing_model')}")
                    logger.info(f"[{comp_domain}] pricing_evidence: {llm_data.get('pricing_evidence')}")
                    logger.info(f"[{comp_domain}] notable_strength: {llm_data.get('notable_strength')}")
                    logger.info(f"[{comp_domain}] notable_weakness: {llm_data.get('notable_weakness')}")

                    # Map to ComparisonResult
                    comparison.products_services = llm_data.get("products_services")
                    comparison.pricing_model = llm_data.get("pricing_model")
                    comparison.pricing_evidence = llm_data.get("pricing_evidence")
                    comparison.target_audience = llm_data.get("target_audience")
                    comparison.value_proposition = llm_data.get("value_proposition")
                    comparison.content_topics = llm_data.get("content_topics")
                    comparison.notable_strength = llm_data.get("notable_strength")
                    comparison.notable_weakness = llm_data.get("notable_weakness")

                except Exception as llm_exc:
                    logger.warning(f"Competitor analysis LLM extraction failed for {comp_domain}: {llm_exc} - using fallback")

                comparison.competitor_audit = comp_seo_audit.model_dump() if hasattr(comp_seo_audit, "model_dump") else comp_seo_audit
                return comp_domain, comparison.model_dump()
            except Exception as e:
                logger.error(f"Failed to compare competitor {comp_domain}: {e}")
                return None

        # 3. Compare each competitor concurrently
        tasks = [process_competitor(domain, crawl) for domain, crawl in competitor_crawls.items()]
        results = await asyncio.gather(*tasks)

        for res in results:
            if res:
                domain, comparison_dict = res
                comparison_results[domain] = comparison_dict

        return comparison_results
