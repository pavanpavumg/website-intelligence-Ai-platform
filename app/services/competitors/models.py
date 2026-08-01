"""
Competitor discovery models.
"""

from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl

from .enums import (
    CompetitorType,
    DiscoveryProvider,
    DiscoveryStatus,
)


class Competitor(BaseModel):
    """
    Represents one discovered competitor.
    """

    name: str

    domain: HttpUrl

    competitor_type: CompetitorType

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score between 0 and 1",
    )

    description: str | None = None

    location: str | None = None


class CompetitorDiscoveryRequest(BaseModel):
    """
    Request sent to the discovery manager.
    """

    target_url: HttpUrl

    max_results: int = Field(default=10, ge=1, le=50)

    provider: DiscoveryProvider = DiscoveryProvider.HYBRID

    location: str | None = None


class CompetitorDiscoveryStatistics(BaseModel):
    """
    Statistics about the discovery process.
    """

    candidates_found: int = 0

    validated: int = 0

    rejected: int = 0

    duration_seconds: float = 0.0


class CompetitorDiscoveryResult(BaseModel):
    """
    Final discovery result.
    """

    status: DiscoveryStatus

    target_url: HttpUrl

    provider: DiscoveryProvider

    competitors: list[Competitor] = Field(default_factory=list)

    statistics: CompetitorDiscoveryStatistics

    errors: list[str] = Field(default_factory=list)

    started_at: datetime

    completed_at: datetime
