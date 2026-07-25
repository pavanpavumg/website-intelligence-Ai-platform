import pytest

from app.services.intelligence.comparison import ComparisonEngine
from app.services.intelligence.enums import FeatureCategory, TechnologyCategory
from app.services.intelligence.models import Feature, Technology, WebsiteSnapshot
from app.services.intelligence.seo_models import SEOAudit


@pytest.mark.asyncio
async def test_comparison():
    target_snapshot = WebsiteSnapshot(
        url="https://target.com",
        domain="target.com",
        raw_content="Target content has a few words.",
        features=[
            Feature(name="Login", category=FeatureCategory.AUTHENTICATION, confidence=1.0),
            Feature(name="Pricing", category=FeatureCategory.PAYMENT, confidence=1.0),
        ],
        technologies=[
            Technology(name="React", category=TechnologyCategory.FRONTEND, confidence=1.0),
        ]
    )

    competitor_snapshot = WebsiteSnapshot(
        url="https://competitor.com",
        domain="competitor.com",
        raw_content="Competitor content has more words in here.",
        features=[
            Feature(name="Login", category=FeatureCategory.AUTHENTICATION, confidence=1.0),
            Feature(name="Blog", category=FeatureCategory.CONTENT, confidence=1.0),
        ],
        technologies=[
            Technology(name="React", category=TechnologyCategory.FRONTEND, confidence=1.0),
            Technology(name="Next.js", category=TechnologyCategory.FRONTEND, confidence=1.0),
        ]
    )

    target_seo = SEOAudit(score=90)
    competitor_seo = SEOAudit(score=80)

    engine = ComparisonEngine()

    result = await engine.compare(
        target_snapshot,
        competitor_snapshot,
        target_seo,
        competitor_seo,
    )

    assert result.overall_score >= 0
    assert result.overall_score <= 100 
    assert result.feature_score == 50.0  # Common="Login" (1) out of Competitor=["Login", "Blog"] (2) -> 50%
    assert result.missing_features == ["Blog"]
