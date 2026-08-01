from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, HttpUrl

from .enums import CrawlProvider, CrawlStatus, CrawlStrategy


class CrawlRequest(BaseModel):
    url: HttpUrl
    strategy: CrawlStrategy = CrawlStrategy.FULL_SITE
    provider: CrawlProvider = CrawlProvider.FIRECRAWL
    max_pages: int = Field(default=50, ge=1, le=1000)
    follow_links: bool = True
    include_subdomains: bool = False
    timeout: int = Field(default=300, ge=30)
    use_cache: bool = True


class CrawledPage(BaseModel):
    url: HttpUrl
    title: str | None = None
    description: str | None = None
    markdown: str | None = None
    html: str | None = None
    status_code: int = 200
    metadata: dict[str, Any] = Field(default_factory=dict)


class CrawlStatistics(BaseModel):
    total_pages: int = 0
    successful_pages: int = 0
    failed_pages: int = 0
    crawl_duration: float = 0.0


class CrawlResult(BaseModel):
    status: CrawlStatus
    provider: CrawlProvider
    root_url: HttpUrl
    pages: list[CrawledPage] = Field(default_factory=list)
    statistics: CrawlStatistics
    started_at: datetime
    completed_at: datetime
    errors: list[str] = Field(default_factory=list)
    crawler_version: int = 1
    firecrawl_options: dict[str, Any] = Field(default_factory=dict)
