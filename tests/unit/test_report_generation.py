import pytest

from app.services.intelligence.report import ReportGenerator
from app.services.intelligence.models import ComparisonResult


@pytest.mark.asyncio
async def test_report_generation():
    comparison1 = ComparisonResult(
        competitor="competitor1.com",
        feature_score=95.0,
        technology_score=95.0,
        seo_score=95.0,
        overall_score=95.0,
        missing_features=[],
        strengths=["Excellent feature coverage."],
        weaknesses=[],
    )

    comparison2 = ComparisonResult(
        competitor="competitor2.com",
        feature_score=70.0,
        technology_score=60.0,
        seo_score=50.0,
        overall_score=60.0,
        missing_features=["API", "AI Assistant"],
        strengths=[],
        weaknesses=["Business features lag behind competitors."],
    )

    generator = ReportGenerator()

    report = await generator.generate(
        target="tezhealth.ai",
        comparisons=[comparison1, comparison2],
    )

    assert report.summary is not None
    assert len(report.recommendations) > 0
    assert len(report.strengths) >= 0
