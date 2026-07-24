"""
SEO analysis models.
"""

from pydantic import BaseModel, Field


class SEOIssue(BaseModel):
    """
    Represents an SEO issue discovered during analysis.
    """

    title: str

    description: str

    severity: str


class SEOAudit(BaseModel):
    """
    Final SEO audit.
    """

    score: int = Field(
        ge=0,
        le=100,
    )

    issues: list[SEOIssue] = Field(default_factory=list)

    recommendations: list[str] = Field(default_factory=list)
