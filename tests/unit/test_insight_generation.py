import pytest

from app.ai.insight_generator import InsightGenerator
from app.ai.providers.base import LLMProvider, LLMResponse
from app.services.intelligence.models import (
    ComparisonResult,
    IntelligenceReport,
    WebsiteSnapshot,
)


class MockLLMProvider(LLMProvider):

    async def generate(self, prompt: str, temperature: float = 0.2) -> LLMResponse:
        return LLMResponse(
            text="## Executive Summary\nMock analysis output.",
            model="mock-model",
            provider="mock",
            latency_ms=10,
        )

    async def health_check(self) -> bool:
        return True


@pytest.mark.asyncio
async def test_insight_generator():
    provider = MockLLMProvider()
    generator = InsightGenerator(provider)

    report = IntelligenceReport(
        target=WebsiteSnapshot(url="https://target.com", domain="target.com"),
        competitors=[
            ComparisonResult(
                competitor="competitor.com",
                feature_score=80.0,
                technology_score=80.0,
                seo_score=80.0,
                overall_score=80.0,
                missing_features=["Dashboard"],
            )
        ],
        strengths=["Strong SEO"],
        weaknesses=["Missing features"],
    )

    markdown = await generator.generate(report)
    assert markdown == "## Executive Summary\nMock analysis output."
