"""
Website Feature Extraction Service.
"""

from __future__ import annotations

from loguru import logger

from app.services.intelligence.models import (
    Feature,
    WebsiteSnapshot,
)

from .feature_rules import FEATURE_MAPPING
from .keywords import FEATURE_KEYWORDS


class FeatureExtractor:
    """
    Detect website capabilities from normalized content.
    """

    async def extract(
        self,
        snapshot: WebsiteSnapshot,
    ) -> WebsiteSnapshot:

        logger.info(
            "Extracting business features from {}",
            snapshot.domain,
        )

        features: list[Feature] = []

        searchable = self._build_search_text(snapshot)

        for feature_name, keywords in FEATURE_KEYWORDS.items():

            confidence = self._confidence(
                searchable,
                keywords,
            )

            if confidence == 0:
                continue

            features.append(
                Feature(
                    name=feature_name.replace(
                        "_",
                        " ",
                    ).title(),
                    category=FEATURE_MAPPING[
                        feature_name
                    ],
                    confidence=confidence,
                    description=f"Detected using keyword matching ({feature_name}).",
                )
            )

        snapshot.features = sorted(
            features,
            key=lambda f: f.confidence,
            reverse=True,
        )

        logger.success(
            "{} features detected",
            len(snapshot.features),
        )

        return snapshot

    def _build_search_text(
        self,
        snapshot: WebsiteSnapshot,
    ) -> str:

        parts: list[str] = []

        if snapshot.title:
            parts.append(snapshot.title)

        if snapshot.description:
            parts.append(snapshot.description)

        if snapshot.raw_content:
            parts.append(snapshot.raw_content)

        headings = snapshot.metadata.get(
            "headings",
            {},
        )

        for values in headings.values():
            parts.extend(values)

        navigation = snapshot.metadata.get(
            "navigation",
            [],
        )

        parts.extend(navigation)

        return " ".join(parts).lower()

    def _confidence(
        self,
        text: str,
        keywords: list[str],
    ) -> float:

        matches = sum(
            1
            for keyword in keywords
            if keyword in text
        )

        if matches == 0:
            return 0.0

        return min(
            1.0,
            round(matches / len(keywords), 2),
        )
