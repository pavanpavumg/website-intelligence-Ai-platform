"""
Provider-specific models.

These models represent raw search results before validation.
"""

from pydantic import BaseModel, Field, HttpUrl


class SearchCandidate(BaseModel):
    """
    One potential competitor returned by a search provider.
    """

    title: str

    url: HttpUrl

    snippet: str

    rank: int = Field(ge=1)


class SearchResponse(BaseModel):
    """
    Raw response returned by a search provider.
    """

    query: str

    candidates: list[SearchCandidate] = Field(default_factory=list)

    provider: str

    duration_seconds: float

    success: bool = True
