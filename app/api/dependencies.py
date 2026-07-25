from functools import lru_cache

from app.services.intelligence.manager import IntelligenceManager
from app.services.intelligence.orchestrator import (
    ComparisonStep,
    CompetitorExtractionStep,
    FeatureExtractionStep,
    ReportGenerationStep,
    SEOAnalysisStep,
    TargetExtractionStep,
    TechnologyDetectionStep,
)
from app.services.intelligence.pipeline import IntelligencePipeline


@lru_cache
def get_intelligence_manager() -> IntelligenceManager:

    pipeline = IntelligencePipeline(
        [
            TargetExtractionStep(),
            CompetitorExtractionStep(),
            FeatureExtractionStep(),
            TechnologyDetectionStep(),
            SEOAnalysisStep(),
            ComparisonStep(),
            ReportGenerationStep(),
        ]
    )

    return IntelligenceManager(
        pipeline
    )
