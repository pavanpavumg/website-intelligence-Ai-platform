"""
Reusable comparison algorithms.
"""

from __future__ import annotations

from app.services.intelligence.models import WebsiteSnapshot


class FeatureComparator:

    @staticmethod
    def compare(
        target: WebsiteSnapshot,
        competitor: WebsiteSnapshot,
    ):

        target_features = {
            feature.name
            for feature in target.features
        }

        competitor_features = {
            feature.name
            for feature in competitor.features
        }

        missing = sorted(
            competitor_features - target_features
        )

        common = (
            target_features &
            competitor_features
        )

        score = (
            100
            if not competitor_features
            else round(
                len(common)
                / len(competitor_features)
                * 100,
                2,
            )
        )

        return score, missing


class TechnologyComparator:

    @staticmethod
    def compare(
        target: WebsiteSnapshot,
        competitor: WebsiteSnapshot,
    ):

        target_stack = {
            technology.name
            for technology in target.technologies
        }

        competitor_stack = {
            technology.name
            for technology in competitor.technologies
        }

        common = (
            target_stack &
            competitor_stack
        )

        score = (
            100
            if not competitor_stack
            else round(
                len(common)
                / len(competitor_stack)
                * 100,
                2,
            )
        )

        return score


class SEOComparator:

    @staticmethod
    def compare(
        target_audit,
        competitor_audit,
    ):

        if competitor_audit.score == 0:
            return 100

        score = (
            target_audit.score
            / competitor_audit.score
        ) * 100

        return round(
            min(score, 100),
            2,
        )


class ContentComparator:

    @staticmethod
    def compare(
        target: WebsiteSnapshot,
        competitor: WebsiteSnapshot,
    ):

        target_words = len(
            (target.raw_content or "").split()
        )

        competitor_words = len(
            (competitor.raw_content or "").split()
        )

        if competitor_words == 0:
            return 100

        score = (
            target_words
            / competitor_words
        ) * 100

        return round(
            min(score, 100),
            2,
        )
