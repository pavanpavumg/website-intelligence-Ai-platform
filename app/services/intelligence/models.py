"""
Domain models for Website Intelligence.
"""

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field, HttpUrl

from .enums import (
    FeatureCategory,
    TechnologyCategory,
    WebsiteType,
    ReportStatus,
)


class Feature(BaseModel):
    """
    Functional capability discovered on a website.
    """

    name: str

    category: FeatureCategory

    description: str | None = None

    confidence: float = Field(
        ge=0,
        le=1,
        default=1.0,
    )


class Technology(BaseModel):
    """
    Technology detected on a website.
    """

    name: str

    category: TechnologyCategory

    version: str | None = None

    confidence: float = Field(
        ge=0,
        le=1,
        default=1.0,
    )


class Pricing(BaseModel):
    """
    Pricing information extracted from a website.
    """

    available: bool = False

    plans: list[str] = Field(default_factory=list)

    currency: str | None = None

    starting_price: float | None = None


class SEOData(BaseModel):
    """
    SEO metadata.
    """

    title: str | None = None

    meta_description: str | None = None

    canonical_url: HttpUrl | None = None

    robots: str | None = None

    h1_count: int = 0

    h2_count: int = 0

    structured_data: bool = False

    sitemap: bool = False


class WebsiteSnapshot(BaseModel):
    """
    Normalized representation of a crawled website.
    """

    url: HttpUrl

    domain: str

    website_type: WebsiteType = WebsiteType.UNKNOWN

    title: str | None = None

    description: str | None = None

    language: str | None = None

    features: list[Feature] = Field(default_factory=list)

    technologies: list[Technology] = Field(default_factory=list)

    pricing: Pricing = Field(default_factory=Pricing)

    seo: SEOData = Field(default_factory=SEOData)

    raw_content: str | None = None

    metadata: dict[str, Any] = Field(default_factory=dict)


class ComparisonResult(BaseModel):
    """
    Comparison between target and competitor.
    """

    competitor: str

    feature_score: float = Field(
        ge=0,
        le=100,
    )

    technology_score: float = Field(
        ge=0,
        le=100,
    )

    seo_score: float = Field(
        ge=0,
        le=100,
    )

    overall_score: float = Field(
        ge=0,
        le=100,
    )

    missing_features: list[str] = Field(default_factory=list)

    strengths: list[str] = Field(default_factory=list)

    weaknesses: list[str] = Field(default_factory=list)


class IntelligenceReport(BaseModel):
    """
    Final AI-generated intelligence report.
    """

    status: ReportStatus = ReportStatus.CREATED

    target: WebsiteSnapshot | None = None

    competitors: list[ComparisonResult] = Field(default_factory=list)

    summary: str | None = None

    strengths: list[str] = Field(default_factory=list)

    weaknesses: list[str] = Field(default_factory=list)

    recommendations: list[str] = Field(default_factory=list)

    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
