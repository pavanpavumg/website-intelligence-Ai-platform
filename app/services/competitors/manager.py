"""
Competitor Discovery Manager

Coordinates the complete competitor discovery workflow.
"""

from __future__ import annotations

from datetime import UTC, datetime
from time import perf_counter

from loguru import logger

from .enums import CompetitorType, DiscoveryProvider, DiscoveryStatus
from .factory import DiscoveryProviderFactory
from .models import (
    Competitor,
    CompetitorDiscoveryRequest,
    CompetitorDiscoveryResult,
    CompetitorDiscoveryStatistics,
)
from .validator import CompetitorValidator


class DiscoveryManager:
    """
    Coordinates competitor discovery.

    Workflow

        Request
           │
           ▼
      Search Provider
           │
           ▼
      Raw Candidates
           │
           ▼
      Validator
           │
           ▼
      Ranked Competitors
           │
           ▼
      DiscoveryResult
    """

    def __init__(self):

        self.validator = CompetitorValidator()

    async def discover(
        self,
        request: CompetitorDiscoveryRequest,
    ) -> CompetitorDiscoveryResult:

        started = datetime.now(UTC)
        timer = perf_counter()

        logger.info(
            "Starting competitor discovery for {}",
            request.target_url,
        )

        provider = DiscoveryProviderFactory.create(
            request.provider,
        )

        search_response = await provider.search(request)

        logger.info(
            "Provider '{}' returned {} candidates",
            provider.provider_name,
            len(search_response.candidates),
        )

        if request.provider == DiscoveryProvider.SEARCH:
            competitors = [
                Competitor(
                    name=c.title,
                    domain=c.url,
                    competitor_type=CompetitorType.DIRECT,
                    confidence=0.90,
                    description=c.snippet,
                )
                for c in search_response.candidates
            ]
        else:
            competitors = await self.validator.validate(
                target=str(request.target_url),
                candidates=search_response.candidates,
                location=request.location,
                max_results=request.max_results,
            )

        competitors = competitors[: request.max_results]

        duration = perf_counter() - timer

        logger.success(
            "Validated {} competitors in {:.2f}s",
            len(competitors),
            duration,
        )

        statistics = CompetitorDiscoveryStatistics(
            candidates_found=len(search_response.candidates),
            validated=len(competitors),
            rejected=len(search_response.candidates) - len(competitors),
            duration_seconds=duration,
        )

        return CompetitorDiscoveryResult(
            status=DiscoveryStatus.SUCCESS,
            target_url=request.target_url,
            provider=request.provider,
            competitors=competitors,
            statistics=statistics,
            errors=[],
            started_at=started,
            completed_at=datetime.now(UTC),
        )
