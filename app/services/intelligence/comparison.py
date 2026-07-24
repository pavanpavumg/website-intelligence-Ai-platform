"""
Website comparison engine.
"""

from __future__ import annotations

from loguru import logger

from app.services.intelligence.models import (
    ComparisonResult,
)

from .comparators import (
    ContentComparator,
    FeatureComparator,
    SEOComparator,
    TechnologyComparator,
)

from .weights import (
    CONTENT_WEIGHT,
    FEATURE_WEIGHT,
    SEO_WEIGHT,
    TECHNOLOGY_WEIGHT,
)


class ComparisonEngine:

    async def compare(
        self,
        target,
        competitor,
        target_audit,
        competitor_audit,
    ) -> ComparisonResult:

        logger.info(
            "Comparing {} vs {}",
            target.domain,
            competitor.domain,
        )

        feature_score, missing = (
            FeatureComparator.compare(
                target,
                competitor,
            )
        )

        technology_score = (
            TechnologyComparator.compare(
                target,
                competitor,
            )
        )

        seo_score = (
            SEOComparator.compare(
                target_audit,
                competitor_audit,
            )
        )

        content_score = (
            ContentComparator.compare(
                target,
                competitor,
            )
        )

        overall = round(
            (
                feature_score * FEATURE_WEIGHT
                + technology_score * TECHNOLOGY_WEIGHT
                + seo_score * SEO_WEIGHT
                + content_score * CONTENT_WEIGHT
            ),
            2,
        )

        return ComparisonResult(
            competitor=competitor.domain,
            feature_score=feature_score,
            technology_score=technology_score,
            seo_score=seo_score,
            overall_score=overall,
            missing_features=missing,
            strengths=[],
            weaknesses=[],
        )
