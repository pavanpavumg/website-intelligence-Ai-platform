"""
Domain models for Website Intelligence.
"""

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field, HttpUrl

from .enums import (
    FeatureCategory,
    ReportStatus,
    TechnologyCategory,
    WebsiteType,
)
from .seo_models import SEOCategoryDetails, CompetitorSEOComparison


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

    products_services: list[str] | None = None
    pricing_model: str | None = None
    pricing_evidence: str | None = None
    target_audience: str | None = None
    value_proposition: str | None = None
    content_topics: list[str] | None = None
    notable_strength: str | None = None
    notable_weakness: str | None = None
    competitor_audit: dict | None = None


# --- Redesigned SaaS Dashboard Models ---

class TargetSummary(BaseModel):
    """
    Descriptive summary of the target website.
    """
    url: str
    domain: str
    title: str | None = None
    description: str | None = None
    language: str | None = None


class ExecutiveSummary(BaseModel):
    """
    Executive observations on market position, strengths, weaknesses, and priorities.
    """
    market_position: str | None = None
    top_strengths: list[str] = Field(default_factory=list)
    top_weaknesses: list[str] = Field(default_factory=list)
    top_opportunities: list[str] = Field(default_factory=list)
    top_risks: list[str] = Field(default_factory=list)
    immediate_priorities: list[str] = Field(default_factory=list)


class FeatureCalculation(BaseModel):
    detected_features: int
    expected_features: int
    coverage_percentage: float


class FeatureAnalysis(BaseModel):
    """
    Detail mapping of detected vs missing features with gap expectations.
    """
    score: float
    max_score: float = 100.0
    weight: float = 30.0
    calculation: FeatureCalculation
    detected: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class TechnologyItem(BaseModel):
    name: str
    confidence: float
    evidence: str | None = None


class TechnologyAnalysis(BaseModel):
    """
    Detailed stack mapping, gap detection, and recommendations.
    """
    score: float
    max_score: float = 100.0
    detected: list[TechnologyItem] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    competitor_technologies: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    estimated_business_impact: str | None = None


class SEOCheck(BaseModel):
    name: str
    status: str  # PASS / FAIL
    points: float
    reason: str | None = None
    evidence: str | None = None
    recommendation: str | None = None
    priority: str | None = None  # High, Medium, Low
    expected_score_improvement: float = 0.0


class CanonicalDetails(BaseModel):
    status: str
    url: str | None = None
    evidence: str | None = None
    confidence: float = 1.0


class StructuredDataDetails(BaseModel):
    status: str
    count: int = 0
    types: list[str] = Field(default_factory=list)


class RobotsDetails(BaseModel):
    status: str
    url: str | None = None
    allows_crawling: bool = True
    contains_sitemap: bool = False
    crawl_delay: float | None = None
    user_agents: list[str] = Field(default_factory=list)


class SitemapDetails(BaseModel):
    status: str
    url: str | None = None
    last_modified: str | None = None


class SEOAnalysis(BaseModel):
    """
    Audit points checklist and aggregated SEO score.
    """
    score: float
    checks: list[SEOCheck] = Field(default_factory=list)
    canonical: CanonicalDetails | None = None
    structured_data: StructuredDataDetails | None = None
    robots: RobotsDetails | None = None
    sitemap: SitemapDetails | None = None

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


class PerformanceAnalysis(BaseModel):
    """
    Extensible performance audit metrics.
    """
    score: float
    checks: list[dict] = Field(default_factory=list)


class ContentAnalysis(BaseModel):
    """
    Audited keyword density and informational content gaps.
    """
    score: float
    checks: list[dict] = Field(default_factory=list)


class CompetitorScoreDict(BaseModel):
    features: float
    technology: float
    seo: float
    performance: float
    content: float


class CompetitorComparisonGap(BaseModel):
    feature_gap: float
    technology_gap: float
    seo_gap: float


class CompetitorAnalysisItem(BaseModel):
    """
    Comparative assessment item for a single competitor.
    """
    name: str
    overall_score: float
    scores: CompetitorScoreDict
    advantages: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    technology_gap: list[str] = Field(default_factory=list)
    feature_gap: list[str] = Field(default_factory=list)
    seo_gap: list[str] = Field(default_factory=list)
    business_gap: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    comparison: CompetitorComparisonGap | None = None


class GapAnalysisItem(BaseModel):
    """
    Identified technical or feature gap where target trails.
    """
    category: str
    current_state: str
    competitor_state: str
    business_impact: str
    priority: str
    estimated_difficulty: str
    expected_score_improvement: float
    recommendation: str


class StrengthItem(BaseModel):
    strength: str
    evidence: str
    impact: str


class WeaknessItem(BaseModel):
    weakness: str
    evidence: str
    impact: str
    recommendation: str | None = None


class RecommendationItem(BaseModel):
    category: str
    priority: str
    issue: str
    evidence: str
    recommendation: str
    business_impact: str
    development_effort: str
    estimated_score_improvement: float
    expected_user_benefit: str | None = None

    # New advanced SEO reporting fields (100% additive)
    estimated_time: str | None = None
    expected_seo_improvement: float | None = None
    expected_business_improvement: str | None = None
    dependencies: list[str] | None = None


class ScoringMethodology(BaseModel):
    feature_weight: float = 30.0
    technology_weight: float = 25.0
    seo_weight: float = 20.0
    performance_weight: float = 10.0
    content_weight: float = 10.0
    business_weight: float = 5.0
    explanation: str | None = None


class OverallScoreDetails(BaseModel):
    score: float
    formula: dict[str, float]
    calculation: dict[str, float]


class IntelligenceReport(BaseModel):
    """
    Final AI-generated intelligence report.
    """
    status: ReportStatus = ReportStatus.CREATED
    target: TargetSummary | WebsiteSnapshot | None = None
    executive_summary: ExecutiveSummary | None = None
    overall_score: OverallScoreDetails | None = None
    feature_analysis: FeatureAnalysis | None = None
    technology_analysis: TechnologyAnalysis | None = None
    seo_analysis: SEOAnalysis | None = None
    performance_analysis: PerformanceAnalysis | None = None
    content_analysis: ContentAnalysis | None = None
    competitor_analysis: list[CompetitorAnalysisItem] = Field(default_factory=list)
    gap_analysis: list[GapAnalysisItem] = Field(default_factory=list)
    strengths: list[StrengthItem | str] = Field(default_factory=list)
    weaknesses: list[WeaknessItem | str] = Field(default_factory=list)
    recommendations: list[RecommendationItem | str] = Field(default_factory=list)
    scoring_methodology: ScoringMethodology = Field(default_factory=ScoringMethodology)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # Keep backward compatibility with old fields
    target_feature_score: float | None = None
    target_technology_score: float | None = None
    target_seo_score: float | None = None
    target_overall_score: float | None = None
    competitors: list[ComparisonResult] = Field(default_factory=list)
    summary: str | None = None
