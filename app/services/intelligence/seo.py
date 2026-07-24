"""
SEO Analysis Engine.
"""

from __future__ import annotations

from loguru import logger

from app.services.intelligence.models import WebsiteSnapshot

from .seo_models import SEOAudit, SEOIssue
from .seo_rules import *


class SEOAnalyzer:
    """
    Performs technical SEO analysis.
    """

    async def analyze(
        self,
        snapshot: WebsiteSnapshot,
    ) -> SEOAudit:

        logger.info(
            "Analyzing SEO for {}",
            snapshot.domain,
        )

        audit = SEOAudit(score=100)

        self._title(snapshot, audit)
        self._description(snapshot, audit)
        self._canonical(snapshot, audit)
        self._robots(snapshot, audit)
        self._headings(snapshot, audit)
        self._schema(snapshot, audit)
        self._sitemap(snapshot, audit)

        audit.score = max(
            0,
            audit.score,
        )

        logger.success(
            "SEO Score = {}",
            audit.score,
        )

        return audit

    def _title(
        self,
        snapshot,
        audit,
    ):

        title = snapshot.seo.title

        if not title:

            audit.score -= 20

            audit.issues.append(
                SEOIssue(
                    title="Missing title",
                    description="No HTML title tag.",
                    severity="high",
                )
            )

            return

        length = len(title)

        if length < TITLE_MIN or length > TITLE_MAX:

            audit.score -= 5

            audit.recommendations.append(
                "Optimize title length (30–60 characters)."
            )

    def _description(
        self,
        snapshot,
        audit,
    ):

        description = snapshot.seo.meta_description

        if not description:

            audit.score -= 15

            audit.issues.append(
                SEOIssue(
                    title="Missing meta description",
                    description="Search engines may auto-generate snippets.",
                    severity="medium",
                )
            )

            return

        length = len(description)

        if (
            length < DESCRIPTION_MIN
            or length > DESCRIPTION_MAX
        ):

            audit.score -= 5

            audit.recommendations.append(
                "Optimize meta description length."
            )

    def _canonical(
        self,
        snapshot,
        audit,
    ):

        if snapshot.seo.canonical_url is None:

            audit.score -= 5

            audit.recommendations.append(
                "Add canonical URL."
            )

    def _robots(
        self,
        snapshot,
        audit,
    ):

        if snapshot.seo.robots is None:

            audit.score -= 5

            audit.recommendations.append(
                "Specify robots meta tag."
            )

    def _headings(
        self,
        snapshot,
        audit,
    ):

        if snapshot.seo.h1_count == 0:

            audit.score -= 10

            audit.issues.append(
                SEOIssue(
                    title="No H1",
                    description="Main heading missing.",
                    severity="high",
                )
            )

        elif snapshot.seo.h1_count > 1:

            audit.score -= 5

            audit.recommendations.append(
                "Use a single H1 tag."
            )

        if snapshot.seo.h2_count < MIN_H2:

            audit.score -= 3

            audit.recommendations.append(
                "Increase H2 usage."
            )

    def _schema(
        self,
        snapshot,
        audit,
    ):

        if not snapshot.seo.structured_data:

            audit.score -= 8

            audit.recommendations.append(
                "Add Schema.org structured data."
            )

    def _sitemap(
        self,
        snapshot,
        audit,
    ):

        if not snapshot.seo.sitemap:

            audit.score -= 5

            audit.recommendations.append(
                "Provide sitemap.xml."
            )
