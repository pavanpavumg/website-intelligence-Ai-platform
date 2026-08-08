"""
SEO analysis models.
"""

from typing import Any
from pydantic import BaseModel, Field


class SEOIssue(BaseModel):
    """
    Represents an SEO issue discovered during analysis.
    """

    title: str

    description: str

    severity: str


class SEOCategoryDetails(BaseModel):
    """
    Detailed scoring and trend models for a specific SEO category.
    """
    score: float
    max_score: float = 100.0
    weight: float
    evidence: str
    recommendations: list[str] = Field(default_factory=list)
    expected_score_improvement: float = 0.0
    
    # Trend Analysis fields
    current: float | None = None
    previous: float | None = None
    change: float | None = None
    trend: str | None = None

    # Content-specific fields
    topic_coverage_percentage: float | None = None
    missing_topics: list[str] | None = None
    estimated_search_opportunity: str | None = None
    expected_organic_growth: str | None = None

    # Local-specific fields
    missing_city_pages: list[str] | None = None
    local_visibility_gap: str | None = None
    expected_traffic_opportunity: str | None = None

    # Verification breakdown fields (100% additive)
    passed_checks: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    lost_points: float = 0.0


class CompetitorSEOComparison(BaseModel):
    """
    Represents a comparison point between target and competitors for a category.
    """
    category: str
    target: float
    competitor_avg: float
    best_competitor: float
    gap: float


class SEOAudit(BaseModel):
    """
    Final SEO audit.
    """

    score: int = Field(
        ge=0,
        le=100,
    )

    issues: list[SEOIssue] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    canonical: Any = None
    structured_data: Any = None
    robots: Any = None
    sitemap: Any = None
    title_evidence: str | None = None
    desc_evidence: str | None = None

    # New advanced SEO auditing categories (100% additive)
    technical_seo: SEOCategoryDetails | None = None
    on_page_seo: SEOCategoryDetails | None = None
    content_seo: SEOCategoryDetails | None = None
    eeat_seo: SEOCategoryDetails | None = None
    local_seo: SEOCategoryDetails | None = None
    authority_seo: SEOCategoryDetails | None = None
    serp_seo: SEOCategoryDetails | None = None
    ux_seo: SEOCategoryDetails | None = None

    competitor_comparisons: list[CompetitorSEOComparison] = Field(default_factory=list)
