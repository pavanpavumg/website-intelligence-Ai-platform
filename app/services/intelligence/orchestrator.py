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
        
        target_feature_score = len(context.target_snapshot.features) if context.target_snapshot else 0
        target_tech_score = len(context.target_snapshot.technologies) if context.target_snapshot else 0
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
