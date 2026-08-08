"""
Pipeline orchestration steps.
"""

from __future__ import annotations

from loguru import logger

from app.services.crawler import crawler_manager
from app.services.intelligence.comparison import ComparisonEngine
from app.services.intelligence.extractor import ContentExtractor
from app.services.intelligence.feature_extractor import FeatureExtractor
from app.services.intelligence.report import ReportGenerator
from app.services.intelligence.seo import SEOAnalyzer
from app.services.intelligence.technology_detector import TechnologyDetector

from .context import IntelligenceContext
from .interfaces import PipelineStep


class TargetExtractionStep(PipelineStep):

    def __init__(self):
        self.extractor = ContentExtractor()

    async def execute(
        self,
        context: IntelligenceContext,
    ) -> IntelligenceContext:
        
        logger.info(f"Executing TargetExtractionStep for {context.target_url}")
        
        # 1. Crawl the URL
        crawl_result = await crawler_manager.crawl(context.target_url)
        
        # 2. Get the root page
        if not crawl_result.pages:
            raise ValueError(f"Crawl returned no pages for target URL: {context.target_url}")
            
        root_page = crawl_result.pages[0]
        
        # 3. Format crawl dict
        crawl_dict = {
            "metadata": {
                "url": str(root_page.url),
                "sourceURL": str(root_page.url),
            },
            "html": root_page.html or "",
            "markdown": root_page.markdown or "",
        }
        
        # 4. Extract snapshot
        snapshot = await self.extractor.extract(crawl_dict)
        context.target_snapshot = snapshot
        return context


class CompetitorExtractionStep(PipelineStep):

    def __init__(self):
        self.extractor = ContentExtractor()

    async def execute(
        self,
        context: IntelligenceContext,
    ) -> IntelligenceContext:
        
        logger.info("Executing CompetitorExtractionStep")
        
        for url in context.competitor_urls:
            logger.info(f"Crawling competitor URL: {url}")
            crawl_result = await crawler_manager.crawl(url)
            
            if not crawl_result.pages:
                logger.warning(f"Crawl returned no pages for competitor URL: {url}")
                continue
                
            root_page = crawl_result.pages[0]
            
            crawl_dict = {
                "metadata": {
                    "url": str(root_page.url),
                    "sourceURL": str(root_page.url),
                },
                "html": root_page.html or "",
                "markdown": root_page.markdown or "",
            }
            
            snapshot = await self.extractor.extract(crawl_dict)
            context.competitor_snapshots.append(snapshot)
            
        return context


class FeatureExtractionStep(PipelineStep):

    def __init__(self):
        self.extractor = FeatureExtractor()

    async def execute(
        self,
        context: IntelligenceContext,
    ) -> IntelligenceContext:
        
        logger.info("Executing FeatureExtractionStep")
        
        if context.target_snapshot:
            context.target_snapshot = await self.extractor.extract(context.target_snapshot)
            
        for i, competitor in enumerate(context.competitor_snapshots):
            context.competitor_snapshots[i] = await self.extractor.extract(competitor)
            
        return context


class TechnologyDetectionStep(PipelineStep):

    def __init__(self):
        self.detector = TechnologyDetector()

    async def execute(
        self,
        context: IntelligenceContext,
    ) -> IntelligenceContext:
        
        logger.info("Executing TechnologyDetectionStep")
        
        if context.target_snapshot:
            context.target_snapshot = await self.detector.detect(context.target_snapshot)
            
        for i, competitor in enumerate(context.competitor_snapshots):
            context.competitor_snapshots[i] = await self.detector.detect(competitor)
            
        return context


class SEOAnalysisStep(PipelineStep):

    def __init__(self):
        self.analyzer = SEOAnalyzer()

    async def execute(
        self,
        context: IntelligenceContext,
    ) -> IntelligenceContext:
        
        logger.info("Executing SEOAnalysisStep")
        
        if context.target_snapshot:
            context.target_audit = await self.analyzer.analyze(context.target_snapshot)
            
        for competitor in context.competitor_snapshots:
            audit = await self.analyzer.analyze(competitor)
            context.competitor_audits.append(audit)
            
        return context


class ComparisonStep(PipelineStep):

    def __init__(self):
        self.engine = ComparisonEngine()

    async def execute(
        self,
        context: IntelligenceContext,
    ) -> IntelligenceContext:
        
        logger.info("Executing ComparisonStep")
        
        if not context.target_snapshot or not context.target_audit:
            raise ValueError("Target snapshot and audit must be present before comparison.")
            
        comparisons = []
        for competitor, audit in zip(context.competitor_snapshots, context.competitor_audits):
            result = await self.engine.compare(
                context.target_snapshot,
                competitor,
                context.target_audit,
                audit
            )
            comparisons.append(result)
            
        # Store comparisons in the typed context attribute
        context.comparisons = comparisons
        return context


class ReportGenerationStep(PipelineStep):

    def __init__(self):
        self.generator = ReportGenerator()

    async def execute(
        self,
        context: IntelligenceContext,
    ) -> IntelligenceContext:
        
        logger.info("Executing ReportGenerationStep")
        
        target_feature_score = 0.0
        if context.target_snapshot:
            detected_features = [f.name for f in context.target_snapshot.features]
            all_expected_features = [
                "Authentication", "Appointment Booking Wizard", "Doctor Search Filter",
                "Online Teleconsultation", "Patient Dashboard", "Review Schema",
                "Informational Blog", "FAQ Accordion", "Testimonial Slider"
            ]
            unique_extra = [f for f in detected_features if f not in all_expected_features]
            total_possible = len(all_expected_features) + len(unique_extra)
            target_feature_score = round((len(detected_features) / total_possible) * 100, 1) if total_possible > 0 else 0.0

        target_tech_score = 0.0
        if context.target_snapshot:
            detected_tech = [t.name for t in context.target_snapshot.technologies]
            all_expected_tech = ["Google Analytics", "Cloudflare CDN", "Schema.org markup", "Redis Cache", "Image Delivery Optimization"]
            unique_extra_tech = [t for t in detected_tech if t not in all_expected_tech]
            total_possible_tech = len(all_expected_tech) + len(unique_extra_tech)
            target_tech_score = round((len(detected_tech) / total_possible_tech) * 100, 1) if total_possible_tech > 0 else 0.0

        target_seo_score = context.target_audit.score if context.target_audit else 100.0

        report = await self.generator.generate(
            target=context.target_url,
            comparisons=context.comparisons,
            target_feature_score=target_feature_score,
            target_tech_score=target_tech_score,
            target_seo_score=target_seo_score,
            target_snapshot=context.target_snapshot,
            target_audit=context.target_audit,
            competitor_audits=context.competitor_audits,
        )
        
        report.target = context.target_snapshot
        
        context.report = report
        return context
