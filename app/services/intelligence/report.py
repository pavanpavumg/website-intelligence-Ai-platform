"""
Executive Report Generator.
"""

from __future__ import annotations

from statistics import mean

from loguru import logger

from app.services.intelligence.models import (
    ComparisonResult,
    IntelligenceReport,
)

from .insights import InsightEngine
from .recommendation_engine import RecommendationEngine
from .templates import EXECUTIVE_SUMMARY


class ReportGenerator:

    async def generate(
        self,
        target: str,
        comparisons: list[ComparisonResult],
    ) -> IntelligenceReport:

        logger.info(
            "Generating report for {}",
            target,
        )

        overall_score = round(
            mean(
                result.overall_score
                for result in comparisons
            ),
            2,
        )

        strengths = []

        weaknesses = []

        recommendations = []

        for result in comparisons:

            strengths.extend(
                InsightEngine.strengths(result)
            )

            weaknesses.extend(
                InsightEngine.weaknesses(result)
            )

            recommendations.extend(
                RecommendationEngine.generate(
                    result
                )
            )

        strengths = sorted(set(strengths))
        weaknesses = sorted(set(weaknesses))
        recommendations = sorted(set(recommendations))

        summary = EXECUTIVE_SUMMARY.format(
            target=target,
            competitors=len(comparisons),
            score=overall_score,
        )

        report = IntelligenceReport(
            summary=summary,
            strengths=strengths,
            weaknesses=weaknesses,
            recommendations=recommendations,
            competitors=comparisons,
        )

        logger.success(
            "Report generated successfully."
        )

        return report
