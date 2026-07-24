from __future__ import annotations

from dataclasses import dataclass, field

from app.services.intelligence.models import (
    WebsiteSnapshot,
    IntelligenceReport,
    ComparisonResult,
)

from app.services.intelligence.seo_models import SEOAudit


@dataclass(slots=True)
class IntelligenceContext:
    """
    Shared pipeline context.
    """

    target_url: str

    competitor_urls: list[str]

    target_snapshot: WebsiteSnapshot | None = None

    competitor_snapshots: list[WebsiteSnapshot] = field(
        default_factory=list
    )

    target_audit: SEOAudit | None = None

    competitor_audits: list[SEOAudit] = field(
        default_factory=list
    )

    comparisons: list[ComparisonResult] = field(
        default_factory=list
    )

    report: IntelligenceReport | None = None
