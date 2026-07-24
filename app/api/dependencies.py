from functools import lru_cache

from app.services.intelligence.manager import IntelligenceManager
from app.services.intelligence.pipeline import IntelligencePipeline
from app.services.intelligence.orchestrator import (
    TargetExtractionStep,
    CompetitorExtractionStep,
    FeatureExtractionStep,
    TechnologyDetectionStep,
    SEOAnalysisStep,
    ComparisonStep,
    ReportGenerationStep,
)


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
