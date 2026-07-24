"""
Recommendation Engine.
"""

from __future__ import annotations

from app.services.intelligence.models import ComparisonResult


class RecommendationEngine:

    @staticmethod
    def generate(
        comparison: ComparisonResult,
    ) -> list[str]:

        recommendations: list[str] = []

        if comparison.feature_score < 80:
            recommendations.append(
                "Implement missing business features."
            )

        if comparison.technology_score < 80:
            recommendations.append(
                "Modernize the technology stack."
            )

        if comparison.seo_score < 80:
            recommendations.append(
                "Improve technical SEO."
            )

        for feature in comparison.missing_features:
            recommendations.append(
                f"Add support for '{feature}'."
            )

        return recommendations
