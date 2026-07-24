"""
Business insight generation.
"""

from app.services.intelligence.models import ComparisonResult


class InsightEngine:

    @staticmethod
    def strengths(
        comparison: ComparisonResult,
    ) -> list[str]:

        strengths = []

        if comparison.feature_score >= 90:
            strengths.append(
                "Excellent feature coverage."
            )

        if comparison.technology_score >= 90:
            strengths.append(
                "Modern technology stack."
            )

        if comparison.seo_score >= 90:
            strengths.append(
                "Strong SEO implementation."
            )

        return strengths

    @staticmethod
    def weaknesses(
        comparison: ComparisonResult,
    ) -> list[str]:

        weaknesses = []

        if comparison.feature_score < 75:
            weaknesses.append(
                "Business features lag behind competitors."
            )

        if comparison.technology_score < 75:
            weaknesses.append(
                "Technology stack requires modernization."
            )

        if comparison.seo_score < 75:
            weaknesses.append(
                "SEO optimization is below competitors."
            )

        return weaknesses
