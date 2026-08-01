from __future__ import annotations

from loguru import logger
from app.agents.base.agent import BaseAgent, AgentMetadata, WorkflowContext
from app.services.intelligence.models import ComparisonResult
from app.services.intelligence.recommendation_engine import RecommendationEngine


class RecommendationAgent(BaseAgent):
    """Orchestrated agent that generates strategic SEO, performance, and feature recommendations."""

    metadata: ClassVar[AgentMetadata] = AgentMetadata(
        name="recommendations",
        depends_on=("content_gap",),
        timeout_seconds=30.0,
    )

    async def run(self, input_data: any, context: WorkflowContext) -> list[str]:
        # 1. Retrieve the content gap output
        content_gap_output = context.get_output("content_gap")
        if not content_gap_output:
            logger.warning("No content gap results - skipping recommendation engine.")
            return ["Analyze competitors to unlock optimization recommendations."]

        keyword_gap = content_gap_output.get("keyword_gap", {})
        if not keyword_gap:
            return ["Keep site assets and feature sets fully up to date."]

        # Calculate all unique missing keywords and count how many competitors cover them
        total_competitors = len(keyword_gap)
        gap_coverage = {}  # topic -> list of competitor domains
        all_competitors_by_topic = {}  # topic -> list of competitor names/domains
        
        for comp_domain, data in keyword_gap.items():
            comp_keywords = data.get("competitor_keywords", [])
            missing_keywords = data.get("missing_keywords_in_target", [])
            for kw in missing_keywords:
                if kw in comp_keywords:
                    if kw not in gap_coverage:
                        gap_coverage[kw] = []
                    gap_coverage[kw].append(comp_domain)

        if not gap_coverage:
            return ["Keep site assets and feature sets fully up to date."]

        # Retrieve target crawled content to check for adjacent/related text
        crawler_output = context.get_output("web_crawler")
        crawl_dict = crawler_output.get("crawl") if isinstance(crawler_output, dict) else getattr(crawler_output, "crawl", {})
        pages = crawl_dict.get("pages", [])
        target_text = ""
        if pages:
            target_text = (pages[0].get("markdown") or "").lower()

        from app.ai.providers.factory import AIProviderFactory
        import json
        
        recommendations = []

        import asyncio
        
        async def process_topic(topic: str, competitors: list[str]) -> str:
            covered_by_count = len(competitors)
            ratio = covered_by_count / total_competitors
            
            # Enforce mathematical priority rule programmatically
            if ratio >= 0.6:
                priority = "high"
            elif ratio >= 0.3:
                priority = "medium"
            else:
                priority = "low"

            # Check target content adjacent context
            related_content = "none found"
            if topic.lower() in target_text:
                idx = target_text.find(topic.lower())
                start = max(0, idx - 100)
                end = min(len(target_text), idx + 100)
                related_content = f"...{target_text[start:end]}..."

            # Construct recommendation prompt
            prompt = f"""You are generating a prioritized content recommendation for a
competitive intelligence report. Base priority strictly on the coverage
data given — do not assign "high" priority to something only one
competitor covers.

GAP TOPIC: {topic}
COVERED BY: {covered_by_count} of {total_competitors} competitors analyzed
COMPETITORS COVERING THIS TOPIC: {", ".join(competitors)}
TARGET'S EXISTING RELATED CONTENT: {related_content}

Priority rule: if covered_by_count / total_competitors >= 0.6,
priority is "high". If >= 0.3, "medium". Otherwise "low".

Output JSON:
{{
  "priority": "high | medium | low",
  "reason": "one sentence citing the actual coverage count, e.g. '4 of 5 competitors publish dedicated content on this topic'",
  "suggested_page": "a specific page title, not generic (e.g. 'Voice AI for Enterprise Support' not 'AI Features Page')",
  "suggested_keywords": ["2-3 keywords specific to the topic and target's actual industry/audience"]
}}

Respond with ONLY the JSON object."""

            try:
                provider = AIProviderFactory.create()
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
                        logger.warning(f"Failed parsing recommendation JSON on attempt {attempt + 1} for gap {topic}: {parse_exc}")

                # Ensure programmatic priority override matches the ratio exactly
                llm_priority = llm_data.get("priority", priority).lower()
                if llm_priority != priority:
                    logger.info(f"Overriding LLM priority '{llm_priority}' with calculated priority '{priority}' for {topic}")
                
                final_priority = priority
                final_reason = llm_data.get("reason") or f"{covered_by_count} of {total_competitors} competitors cover this topic."
                final_page = llm_data.get("suggested_page") or f"{topic.title()} Integration Guide"
                final_keywords = llm_data.get("suggested_keywords") or [topic]

                return f"[{final_priority.upper()}] {final_page}: {final_reason} (Keywords: {', '.join(final_keywords)})"
            except Exception as e:
                logger.warning(f"Failed to generate LLM recommendation for gap {topic}: {e} - using static fallback")
                return f"[{priority.upper()}] Implement missing business feature '{topic}' covered by {covered_by_count} competitor(s)."

        # Limit to top 6 gaps to avoid hitting Gemini free-tier rate limits
        gap_items = list(gap_coverage.items())[:6]
        tasks = [process_topic(topic, comps) for topic, comps in gap_items]
        recommendations = list(await asyncio.gather(*tasks))

        if not recommendations:
            recommendations.append("Keep site assets and feature sets fully up to date.")

        return sorted(recommendations)
