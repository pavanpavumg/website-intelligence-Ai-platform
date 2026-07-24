"""
API schemas for competitor discovery.
"""

from pydantic import BaseModel, Field, HttpUrl


class CompetitorDiscoverRequest(BaseModel):
    """
    Incoming API request.
    """

    url: HttpUrl = Field(
        description="Target company website"
    )

    max_results: int = Field(
        default=10,
        ge=1,
        le=50,
    )


class CompetitorResponse(BaseModel):
    """
    One competitor returned to the client.
    """

    name: str

    domain: HttpUrl

    confidence: float

    competitor_type: str

    description: str | None = None


class CompetitorDiscoverResponse(BaseModel):
    """
    API response.
    """

    company: HttpUrl

    competitors: list[CompetitorResponse]

    total: int

    duration_seconds: float
