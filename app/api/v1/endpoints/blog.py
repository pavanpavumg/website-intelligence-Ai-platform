from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.services.intelligence.blog import BlogDiscoveryService

router = APIRouter(
    prefix="/blog",
    tags=["Blog Analysis"],
)


from typing import Any

class BlogDiscoveryInput(BaseModel):
    target_url: str = Field(..., description="The main URL/domain of the site to scan.")
    max_blog_posts: int = Field(default=20, ge=1, le=100, description="Max blog post URLs to discover.")
    start_date: str | None = Field(default=None, description="Filter posts published on or after this date (YYYY-MM-DD).")
    end_date: str | None = Field(default=None, description="Filter posts published on or before this date (YYYY-MM-DD).")
    include_unknown_dates: bool = Field(default=False, description="Whether to include blog posts with unknown publish dates.")


class BlogDiscoveryResponse(BaseModel):
    target_url: str
    blog_discovery_status: str
    discovered_urls: list[str]
    total_pages_fetched: int
    max_blog_posts_limit: int
    discovery_evidence: dict[str, dict[str, Any]] | None = None


class ExtractedBlogPost(BaseModel):
    url: str
    title: str
    publish_date: str
    word_count: int
    key_topics: list[str]
    headings: dict[str, list[str]]


class BlogSuggestion(BaseModel):
    category: str
    suggestion: str
    evidence: str
    priority: str


class BlogAnalysisResponse(BaseModel):
    target_url: str
    blog_discovery_status: str
    total_pages_fetched: int
    extracted_posts: list[ExtractedBlogPost]
    suggestions: list[BlogSuggestion]
    discovery_evidence: dict[str, dict[str, Any]] | None = None


@router.post(
    "/discover",
    response_model=BlogDiscoveryResponse,
    status_code=status.HTTP_200_OK,
    summary="Discover own-site blog posts",
)
async def discover_blog_posts(request: BlogDiscoveryInput) -> BlogDiscoveryResponse:
    """
    Scans sitemaps and indexes to discover own-site blog post URLs.
    """
    service = BlogDiscoveryService()
    try:
        result = await service.discover(
            target_url=request.target_url,
            max_blog_posts=request.max_blog_posts,
            start_date=request.start_date,
            end_date=request.end_date,
            include_unknown_dates=request.include_unknown_dates,
        )
        return BlogDiscoveryResponse(**result)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )


@router.post(
    "/analyze",
    response_model=BlogAnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze own-site blog posts and suggestions",
)
async def analyze_blog_posts(request: BlogDiscoveryInput) -> BlogAnalysisResponse:
    """
    Discovers, extracts, and generates suggestions for own-site blog posts.
    """
    service = BlogDiscoveryService()
    try:
        result = await service.analyze(
            target_url=request.target_url,
            max_blog_posts=request.max_blog_posts,
            start_date=request.start_date,
            end_date=request.end_date,
            include_unknown_dates=request.include_unknown_dates,
        )
        return BlogAnalysisResponse(**result)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )
