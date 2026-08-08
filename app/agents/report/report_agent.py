from __future__ import annotations

from loguru import logger
from app.agents.base.agent import BaseAgent, AgentMetadata, WorkflowContext
from app.services.intelligence.models import ComparisonResult
from app.services.intelligence.report import ReportGenerator


class ReportAgent(BaseAgent):
    """Orchestrated agent that compiles a final executive report summarizing audit metrics and gaps."""

    metadata: ClassVar[AgentMetadata] = AgentMetadata(
        name="report_generator",
        depends_on=("recommendations",),
        timeout_seconds=30.0,
    )

    async def run(self, input_data: any, context: WorkflowContext) -> dict:
        # 1. Retrieve the target website URL
        crawler_output = context.get_output("web_crawler")
        target_url = getattr(crawler_output, "url", None) or crawler_output.get("url") if crawler_output else "http://unknown"

        # 2. Retrieve competitor comparisons list
        analysis_results = context.get_output("competitor_analysis") or {}
        comparisons_list = []
        for comp_domain, comp_data in analysis_results.items():
            try:
                comparisons_list.append(ComparisonResult(**comp_data))
            except Exception as e:
                logger.error(f"Failed to load comparison data for {comp_domain}: {e}")

        # 3. Handle case where no comparisons are available
        if not comparisons_list:
            logger.warning("No comparisons found - generating a basic report placeholder.")
            return {
                "summary": "No competitor data was available to generate comparison reports.",
                "strengths": [],
                "weaknesses": [],
                "recommendations": [],
                "competitors": [],
            }

        # 4. Retrieve pre-computed recommendations, content gaps, and compute target raw scores
        recommendations = context.get_output("recommendations") or []
        
        content_gap_output = context.get_output("content_gap") or {}
        keyword_gap = content_gap_output.get("keyword_gap", {})
        content_gaps = set()
        for comp, data in keyword_gap.items():
            for kw in data.get("missing_keywords_in_target", []):
                content_gaps.add(kw)
        content_gaps_list = sorted(list(content_gaps))

        # Re-build target snapshot to get target scores
        target_feature_score = 0
        target_tech_score = 0
        target_seo_score = 100.0

        crawl_dict = crawler_output.get("crawl") if isinstance(crawler_output, dict) else getattr(crawler_output, "crawl", {})
        pages = crawl_dict.get("pages", [])
        if pages:
            homepage = pages[0]
            root_url = crawl_dict.get("root_url") or target_url
            
            from app.services.intelligence.extractor import ContentExtractor
            from app.services.intelligence.feature_extractor import FeatureExtractor
            from app.services.intelligence.technology_detector import TechnologyDetector
            
            extractor = ContentExtractor()
            feature_extractor = FeatureExtractor()
            tech_detector = TechnologyDetector()
            
            snapshot = await extractor.extract({
                "html": homepage.get("html") or "",
                "markdown": homepage.get("markdown") or "",
                "metadata": {"sourceURL": str(homepage.get("url") or root_url)}
            })
            snapshot = await feature_extractor.extract(snapshot)
            snapshot = await tech_detector.detect(snapshot)
            
            detected_features = [f.name for f in snapshot.features]
            all_expected_features = [
                "Authentication", "Appointment Booking Wizard", "Doctor Search Filter",
                "Online Teleconsultation", "Patient Dashboard", "Review Schema",
                "Informational Blog", "FAQ Accordion", "Testimonial Slider"
            ]
            unique_extra = [f for f in detected_features if f not in all_expected_features]
            total_possible = len(all_expected_features) + len(unique_extra)
            target_feature_score = round((len(detected_features) / total_possible) * 100, 1) if total_possible > 0 else 0.0
            
            detected_tech = [t.name for t in snapshot.technologies]
            all_expected_tech = ["Google Analytics", "Cloudflare CDN", "Schema.org markup", "Redis Cache", "Image Delivery Optimization"]
            unique_extra_tech = [t for t in detected_tech if t not in all_expected_tech]
            total_possible_tech = len(all_expected_tech) + len(unique_extra_tech)
            target_tech_score = round((len(detected_tech) / total_possible_tech) * 100, 1) if total_possible_tech > 0 else 0.0

        target_seo_dict = context.get_output("seo_audit")
        if target_seo_dict and "score" in target_seo_dict:
            target_seo_score = target_seo_dict["score"]

        competitor_audits_list = [getattr(c, "competitor_audit", None) for c in comparisons_list]

        # 5. Generate the intelligence report
        generator = ReportGenerator()
        report = await generator.generate(
            target=str(target_url),
            comparisons=comparisons_list,
            recommendations=recommendations,
            target_feature_score=target_feature_score,
            target_tech_score=target_tech_score,
            target_seo_score=target_seo_score,
            content_gaps=content_gaps_list,
            target_snapshot=snapshot if 'snapshot' in locals() else None,
            target_audit=target_seo_dict,
            competitor_audits=competitor_audits_list,
        )

        def clean_empty_fields(d: any) -> any:
            if isinstance(d, dict):
                return {
                    k: clean_empty_fields(v)
                    for k, v in d.items()
                    if v is not None and (not isinstance(v, (list, dict, set)) or len(v) > 0)
                }
            elif isinstance(d, list):
                cleaned_list = [clean_empty_fields(v) for v in d]
                return [v for v in cleaned_list if v is not None and (not isinstance(v, (list, dict, set)) or len(v) > 0)]
            return d

        return clean_empty_fields(report.model_dump())
