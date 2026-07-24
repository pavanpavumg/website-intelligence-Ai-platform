import pytest

from app.services.intelligence.models import SEOData
from app.services.intelligence.models import WebsiteSnapshot
from app.services.intelligence.seo import SEOAnalyzer


@pytest.mark.asyncio
async def test_seo_score():

    snapshot = WebsiteSnapshot(
        url="https://example.com",
        domain="example.com",
        seo=SEOData(
            title="Example",
            meta_description="Short",
            h1_count=2,
            h2_count=1,
            structured_data=False,
            sitemap=False,
        ),
    )

    analyzer = SEOAnalyzer()

    audit = await analyzer.analyze(snapshot)

    assert audit.score < 100
    assert len(audit.recommendations) > 0
