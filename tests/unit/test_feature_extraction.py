import pytest
from pydantic import HttpUrl

from app.services.intelligence.feature_extractor import FeatureExtractor
from app.services.intelligence.models import WebsiteSnapshot


@pytest.mark.asyncio
async def test_extract_features():
    extractor = FeatureExtractor()

    snapshot = WebsiteSnapshot(
        url=HttpUrl("https://example.com"),
        domain="example.com",
        title="Example SaaS portal login",
        description="Enterprise SaaS platform plans pricing.",
        raw_content="Welcome to our documentation. View our pricing plans.",
        metadata={
            "headings": {
                "h1": ["Create Account today"]
            },
            "navigation": ["Sign In", "Pricing"]
        }
    )

    result = await extractor.extract(snapshot)

    assert len(result.features) > 0
    
    # "Authentication" keyword list: "login", "sign in", "sign up", "register", "create account", "forgot password"
    # Matches found in Compiled Text:
    # 1. "login" (title)
    # 2. "create account" (h1)
    # 3. "sign in" (navigation)
    # Total keywords: 6. Matches: 3. Confidence score: round(3/6, 2) = 0.5
    auth_feature = next((f for f in result.features if f.name == "Authentication"), None)
    assert auth_feature is not None
    assert auth_feature.confidence == 0.5
