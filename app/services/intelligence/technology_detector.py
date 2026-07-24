"""
Technology Detection Service.
"""

from __future__ import annotations

from loguru import logger

from app.services.intelligence.models import (
    Technology,
    WebsiteSnapshot,
)

from .technology_signatures import TECH_SIGNATURES


class TechnologyDetector:
    """
    Detects technologies used by a website.
    """

    async def detect(
        self,
        snapshot: WebsiteSnapshot,
    ) -> WebsiteSnapshot:

        logger.info(
            "Detecting technologies for {}",
            snapshot.domain,
        )

        searchable = self._searchable_text(snapshot)

        detected: list[Technology] = []

        for name, rule in TECH_SIGNATURES.items():

            confidence = self._confidence(
                searchable,
                rule["signatures"],
            )

            if confidence == 0:
                continue

            detected.append(
                Technology(
                    name=name,
                    category=rule["category"],
                    confidence=confidence,
                )
            )

        snapshot.technologies = sorted(
            detected,
            key=lambda item: item.confidence,
            reverse=True,
        )

        logger.success(
            "{} technologies detected",
            len(snapshot.technologies),
        )

        return snapshot

    def _searchable_text(
        self,
        snapshot: WebsiteSnapshot,
    ) -> str:

        values: list[str] = []

        if snapshot.raw_content:
            values.append(snapshot.raw_content)

        if snapshot.title:
            values.append(snapshot.title)

        if snapshot.description:
            values.append(snapshot.description)

        for value in snapshot.metadata.values():
            values.append(str(value))

        return " ".join(values).lower()

    def _confidence(
        self,
        text: str,
        signatures: list[str],
    ) -> float:

        hits = sum(
            1
            for signature in signatures
            if signature.lower() in text
        )

        if hits == 0:
            return 0.0

        return min(
            1.0,
            round(hits / len(signatures), 2),
        )
